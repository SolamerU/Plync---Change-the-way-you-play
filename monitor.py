import ctypes
import shutil
import sys
import threading
import time
from datetime import datetime, timedelta

import psutil

import winlock
from config import GAME_PROCESSES, log, now, save_config
from i18n import fmt_minutes, t

MAX_TICK_GAP = 10          # 절전 등으로 시간이 건너뛰어도 한 번에 최대 10초만 누적
WARN_STEPS = (10, 5, 3, 1)  # 쉬는 시간 N분 전 안내
MAX_REST_MIN = 480          # 쉬는 시간 최대 길이 (8시간)


def idle_seconds():
    """마지막 키보드·마우스 입력 이후 지난 시간(초). Windows가 아니면 None."""
    if sys.platform != "win32":
        return None

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return None
    ctypes.windll.kernel32.GetTickCount.restype = ctypes.c_uint
    tick = ctypes.windll.kernel32.GetTickCount()
    return ((tick - info.dwTime) & 0xFFFFFFFF) / 1000.0


class Monitor(threading.Thread):
    """
    흐름
      게임 타이머 시작 -> 게임이 실행 중이고 일시정지가 아닐 때만 시간이 줄어듦
      -> 10/5/3/1분 전에 화면 위쪽에 안내 -> 0이 되면 쉬는 시간 시작
      쉬는 시간: 전체 화면 잠금 + 창 닫기 + 게임 종료 -> 시간이 끝나면 잠금 해제
    """

    def __init__(self, cfg, bus, show_toast, show_banner, lockscreen):
        super().__init__(daemon=True)
        self.cfg = cfg
        self.bus = bus
        self.show_toast = show_toast
        self.show_banner = show_banner
        self.lockscreen = lockscreen
        self._mu = threading.Lock()
        self._halt = threading.Event()
        self.play_limit = None       # 게임 타이머 길이 (초)
        self.play_used = 0.0         # 실제로 플레이한 시간 (초)
        self.rest_len = 0            # 타이머가 끝나면 쉴 시간 (분)
        self.warned = set()
        self.rest_deadline = None    # 쉬는 시간이 끝나는 시각 (monotonic)
        self.paused = False
        self.session_active = 0.0
        self.warn_level = 0
        self._games = None
        self._last_tick = None
        self._n = 0
        self._last_notice = {}

    def stop(self):
        self._halt.set()

    # ---------- UI에서 호출하는 명령 ----------
    def start_game_timer(self, play_min, rest_min):
        """성공하면 None, 실패하면 화면에 보여줄 오류 문구를 돌려준다."""
        max_play = int(self.cfg.get("max_play_min", 120))
        min_rest = int(self.cfg.get("min_rest_min", 10))
        if play_min > max_play:
            return t("e_max", n=max_play)
        if rest_min < min_rest:
            return t("e_minrest", n=min_rest)
        if rest_min > MAX_REST_MIN:
            return t("e_maxrest", n=MAX_REST_MIN)
        with self._mu:
            if self.rest_deadline is not None:
                return t("e_resting")
            self.play_limit = play_min * 60.0
            self.play_used = 0.0
            self.rest_len = rest_min
            self.warned = {s for s in WARN_STEPS if s > play_min}   # 타이머보다 긴 안내는 건너뜀
        return None

    def cancel_game_timer(self):
        with self._mu:
            self.play_limit = None
            self.play_used = 0.0
            self.warned = set()

    def status(self):
        """남은 게임 시간(초). 타이머가 꺼져 있으면 None."""
        with self._mu:
            if self.play_limit is None:
                return None
            return max(0.0, self.play_limit - self.play_used)

    def rest_remaining(self):
        """쉬는 시간이 남은 초. 쉬는 시간이 아니면 None."""
        with self._mu:
            if self.rest_deadline is None:
                return None
            return max(0.0, self.rest_deadline - time.monotonic())

    # ---------- 쉬는 시간 ----------
    def begin_rest(self, secs):
        secs = float(secs)
        until = now() + timedelta(seconds=secs)
        with self._mu:
            self.rest_deadline = time.monotonic() + secs
            self.play_limit = None
            self.play_used = 0.0
            self.warned = set()
        self.cfg["rest_until"] = until.isoformat()
        save_config(self.cfg)
        self.bus.post(self.lockscreen.show, until)       # 화면을 먼저 덮고
        threading.Thread(target=self._clear_screen, daemon=True).start()   # 뒤에서 프로그램을 정리

    def resume_rest(self):
        """쉬는 시간 도중 프로그램이 꺼졌다 다시 켜져도 남은 시간만큼 다시 잠근다."""
        raw = self.cfg.get("rest_until") or ""
        if not raw:
            return
        try:
            secs = (datetime.fromisoformat(raw) - now()).total_seconds()
        except ValueError:
            secs = 0
        if secs > 0:
            self.begin_rest(min(secs, MAX_REST_MIN * 60))
        else:
            self.cfg["rest_until"] = ""
            save_config(self.cfg)

    def _end_rest(self):
        with self._mu:
            self.rest_deadline = None
        self.cfg["rest_until"] = ""
        save_config(self.cfg)
        self.notify("rest-end", t("rest_end_t"), t("rest_end_b"), kind="success", cooldown=0)

    def _clear_screen(self):
        try:
            time.sleep(1.0)
            winlock.close_all_windows()      # 정중하게 닫기 요청 (저장 여부를 묻는 앱은 잠금 화면 뒤에서 기다림)
            time.sleep(6.0)
            games = self.find_games()
            if games:
                self.kill(games)             # 게임은 강제 종료
        except Exception as e:
            log(f"clear screen failed: {e!r}")

    def _banner(self, minutes):
        if minutes <= 1:
            text, kind, duration = t("rest_warn_last"), "error", 14000
        else:
            text, kind, duration = t("rest_warn", n=minutes), "warn", 9000
        self.bus.post(self.show_banner, text, kind=kind, duration=duration)

    # ---------- 감시 루프 ----------
    def run(self):
        while not self._halt.is_set():
            try:
                self.tick()
            except Exception as e:
                log(f"monitor error: {e!r}")
            self._halt.wait(1)

    def tick(self):
        mono = time.monotonic()
        delta = 0.0 if self._last_tick is None else min(mono - self._last_tick, MAX_TICK_GAP)
        self._last_tick = mono
        self._n += 1

        remaining = self.rest_remaining()
        if remaining is not None:                # 쉬는 시간 중
            if remaining <= 0:
                self._end_rest()
            elif self._n % 3 == 0:
                games = self.find_games()
                if games:
                    self.kill(games)
            return

        if self._games is None or self._n % 3 == 1:
            self._games = self.find_games()
        games = self._games

        if not games:
            self.paused = False
            self.session_active = 0.0
            self.warn_level = 0
        else:
            paused = self._is_paused(games)
            self._set_paused(paused)
            if not paused:
                self._track_session(delta)
                self._count_timer(delta)

        if self._n % 3 == 0:
            self.check_storage()

    # ---------- 일시정지 ----------
    def _is_paused(self, games):
        for plist in games.values():
            for p in plist:
                try:
                    if p.status() == psutil.STATUS_STOPPED:
                        return True
                except psutil.Error:
                    pass
        limit = float(self.cfg.get("pause_idle_min", 5)) * 60
        idle = idle_seconds()
        return limit > 0 and idle is not None and idle >= limit

    def _set_paused(self, paused):
        if paused == self.paused:
            return
        self.paused = paused
        if paused:
            self.notify("pause-on", t("pause_on_t"), t("pause_on_b"), cooldown=0, duration=6000)
        else:
            self.notify("pause-off", t("pause_off_t"), t("pause_off_b"), kind="success", cooldown=0, duration=5000)

    # ---------- 플레이 시간 ----------
    def _track_session(self, delta):
        self.session_active += delta
        interval = max(1, int(self.cfg["warn_interval_min"]))
        level = int(self.session_active // (interval * 60))
        if level > self.warn_level:
            self.warn_level = level
            self.notify(f"play-{level}", t("play_warn_t"),
                        t("play_warn_b", label=fmt_minutes(level * interval)),
                        kind="warn", cooldown=0, duration=12000)

    def _count_timer(self, delta):
        with self._mu:
            if self.play_limit is None:
                return
            self.play_used += delta
            left = self.play_limit - self.play_used
            rest_min = self.rest_len
            due = [s for s in WARN_STEPS if s not in self.warned and left <= s * 60]
            self.warned.update(due)
        if due:
            self._banner(min(due))
        if left <= 0:
            self.begin_rest(rest_min * 60)

    # ---------- 게임 감지 / 종료 / 저장공간 ----------
    def find_games(self):
        names = {}
        for title, exes in GAME_PROCESSES.items():
            for exe in exes:
                names[exe.lower()] = title
        for exe in self.cfg.get("extra_game_processes", []):
            names[exe.lower()] = "게임"

        found = {}
        for p in psutil.process_iter(["name", "exe", "cmdline"]):
            try:
                name = (p.info["name"] or "").lower()
                exe_path = p.info["exe"] or ""
                title = None
                if name in names:
                    title = names[name]
                elif "steamapps\\common\\" in (exe_path or " ".join(p.info["cmdline"] or [])).lower():
                    source = exe_path or " ".join(p.info["cmdline"] or [])
                    idx = source.lower().index("steamapps\\common\\") + len("steamapps\\common\\")
                    title = "Steam · " + source[idx:].split("\\")[0].strip('"')
                elif name in ("javaw.exe", "java.exe"):
                    cmd = " ".join(p.info["cmdline"] or []).lower()
                    if "minecraft" in cmd:
                        title = "Minecraft"
                if title:
                    found.setdefault(title, []).append(p)
            except (psutil.Error, OSError, ValueError):
                continue
        return found

    def kill(self, groups):
        procs = [p for plist in groups.values() for p in plist]
        for p in procs:
            try:
                p.terminate()
            except psutil.Error:
                pass
        _, alive = psutil.wait_procs(procs, timeout=5)
        for p in alive:
            try:
                p.kill()
            except psutil.Error:
                pass
        log(f"killed: {', '.join(groups.keys())}")

    def check_storage(self):
        threshold = float(self.cfg["storage_threshold_gb"]) * 1024 ** 3
        for drive in self.cfg["storage_drives"]:
            try:
                free = shutil.disk_usage(drive).free
            except OSError:
                continue
            if free < threshold:
                self.notify(f"storage-{drive}", t("storage_err"), kind="error", action="storage",
                            duration=0, cooldown=1800, sound="error")

    def notify(self, key, title, body="", kind="info", action=None, duration=8000, cooldown=30, sound="notify"):
        tm = time.monotonic()
        last = self._last_notice.get(key)
        if last is not None and tm - last < cooldown:
            return
        self._last_notice[key] = tm
        self.bus.post(self.show_toast, title, body, kind=kind, action=action, duration=duration, sound=sound)
