import os
import re
import threading
from pathlib import Path

from config import log
from i18n import t

try:
    import winreg
except ImportError:  # Windows가 아닌 환경에서 import만 해볼 때
    winreg = None

ACF_RE = re.compile(r'"(\w+)"\s+"([^"]*)"')
VDF_PATH_RE = re.compile(r'"path"\s+"([^"]+)"')
PARTIAL_EXT = (".tmp", ".part", ".crdownload")


def with_josa(word):
    """단어 끝 글자 받침 여부에 따라 '이' 또는 '가'를 붙인다. (한국어 문구에서만 사용)"""
    if not word:
        return word
    last = word[-1]
    code = ord(last) - 0xAC00
    if 0 <= code <= 11171:                      # 한글 음절
        has_batchim = code % 28 != 0
    elif last.isdigit():                        # 숫자는 한국어 발음 기준
        has_batchim = last in "013678"          # 영, 일, 삼, 육, 칠, 팔
    else:                                       # 그 밖의 문자는 '가'로 처리
        has_batchim = False
    return word + ("이" if has_batchim else "가")


def to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def steam_root():
    if winreg:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                path, _ = winreg.QueryValueEx(key, "SteamPath")
                return Path(path)
        except OSError:
            pass
    for env in ("ProgramFiles(x86)", "ProgramFiles"):
        base = os.environ.get(env)
        if base and (Path(base) / "Steam").is_dir():
            return Path(base) / "Steam"
    return None


def steam_apps_dirs(cfg):
    dirs = []
    # 1) 설정 파일에 직접 적은 경로는 항상 포함
    for p in cfg.get("steam_libraries", []):
        if p:
            dirs.append(Path(p))
    # 2) 자동 탐지 (기본 설치 경로 + libraryfolders.vdf)
    root = steam_root()
    if root:
        dirs.append(root / "steamapps")
        vdf = root / "steamapps" / "libraryfolders.vdf"
        try:
            text = vdf.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            text = ""
        for m in VDF_PATH_RE.finditer(text):
            dirs.append(Path(m.group(1).replace("\\\\", "\\")) / "steamapps")
    unique = []
    for d in dirs:
        if d.is_dir() and d not in unique:
            unique.append(d)
    return unique


def dir_size(path):
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


class DownloadWatcher(threading.Thread):
    INTERVAL = 5

    def __init__(self, cfg, bus, show_toast, record=None):
        super().__init__(daemon=True)
        self.cfg = cfg
        self.bus = bus
        self.show_toast = show_toast
        self.record = record or (lambda kind, name: None)   # 설치/삭제 기록 (이메일용)
        self._halt = threading.Event()
        self.first = True          # 첫 스캔은 기준선만 잡고 알림은 띄우지 않음
        self.steam_known = {}
        self.folder_seen = {}

    def stop(self):
        self._halt.set()

    def run(self):
        while not self._halt.is_set():
            try:
                self.scan_steam()
                self.scan_folders()
                self.first = False
            except Exception as e:
                log(f"download watcher error: {e!r}")
            self._halt.wait(self.INTERVAL)

    # ---------- 알림 (소리: error = 정지/취소, start = 시작/재개, notify = 그 밖) ----------
    def _toast(self, title, body="", kind="info", sound="notify", duration=6000):
        self.bus.post(self.show_toast, title, body, kind=kind, duration=duration, sound=sound)

    def emit_queued(self, name):
        self._toast(t("dl_queued", name=name, name_i=with_josa(name)))

    def emit_started(self, name):
        self._toast(t("dl_started", name=name), sound="start")

    def emit_paused(self, name):
        self._toast(t("dl_paused", name=name), kind="warn", sound="error")

    def emit_resumed(self, name):
        self._toast(t("dl_resumed", name=name), sound="start")

    def emit_cancelled(self, name):
        self._toast(t("dl_cancelled", name=name), kind="error", sound="error")

    def emit_ready(self, name):
        self._toast(name, t("dl_ready"), kind="success", duration=8000)

    def emit_update_queued(self, name):
        self._toast(t("up_queued", name=name))

    def emit_update_started(self, name):
        self._toast(t("up_started", name=name), sound="start")

    def emit_update_ready(self, name):
        self._toast(t("up_done", name=name), t("dl_ready"), kind="success", duration=8000)

    # ---------- 스팀 ----------
    def _read_steam(self):
        current = {}
        for apps in steam_apps_dirs(self.cfg):
            dl_root = apps / "downloading"
            for acf in apps.glob("appmanifest_*.acf"):
                try:
                    data = dict(ACF_RE.findall(acf.read_text(encoding="utf-8", errors="ignore")))
                except OSError:
                    continue
                appid = data.get("appid")
                if not appid:
                    continue
                work = dl_root / appid
                busy = work.is_dir()
                flags = to_int(data.get("StateFlags"))
                current[f"steam:{appid}"] = {
                    "name": data.get("name", f"Steam {appid}"),
                    "done": bool(flags & 4) and not busy,   # 4 = 설치 완료 상태 비트
                    "busy": busy,
                    "size": dir_size(work) if busy else 0,
                    "lib": str(apps),
                }
        return current

    def steam_inventory(self):
        """지금 설치되어 있는 스팀 게임 이름 목록 (첫 이메일 보고용)."""
        try:
            return sorted(info["name"] for info in self._read_steam().values() if info["done"])
        except Exception as e:
            log(f"inventory failed: {e!r}")
            return []

    @staticmethod
    def _phase_now(info):
        if info["done"]:
            return "ready"
        if info["busy"] and info["size"] > 0:
            return "downloading"
        return "queued"

    def _emit_new(self, name, phase):
        if phase == "ready":
            self.emit_ready(name)
            self.record("installed", name)
        elif phase == "downloading":
            self.emit_started(name)
        else:
            self.emit_queued(name)

    def _step(self, name, info, prev):
        phase, update, still, size = prev["phase"], prev["update"], prev["still"], info["size"]

        # 1) 다음 상태 결정
        if info["done"]:
            new = "ready"
        elif not info["busy"]:
            # 다운로드 폴더가 사라짐 = 취소 (큐 대기 중인 항목은 그대로 대기)
            new = "cancelled" if phase in ("downloading", "paused") else phase
            still = 0
        elif size != prev["size"] and size > 0:
            # 용량이 조금이라도 바뀌면 활동 중 (Steam이 임시 파일을 줄였다 늘리는 경우도 있음)
            new, still = "downloading", 0
        elif phase == "downloading":
            still += 1
            new = "paused" if still >= 2 else "downloading"   # 약 10초 동안 변화 없음
        elif phase in ("ready", "cancelled"):
            new, still = "queued", 0
        else:
            new = phase   # queued 또는 paused 유지

        if new != phase:
            log(f"[download] {name}: {phase} -> {new} (size {prev['size']} -> {size})")

        # 2) 상태가 바뀐 경우에만 알림
        if new == "ready":
            if phase not in ("ready", "cancelled"):
                if update:
                    self.emit_update_ready(name)
                else:
                    self.emit_ready(name)
                    self.record("installed", name)
            update = False
        elif new == "cancelled":
            if phase != "cancelled":
                self.emit_cancelled(name)
            update = False
        elif new == "paused" and phase == "downloading":
            self.emit_paused(name)
        elif new == "downloading" and phase != "downloading":
            if phase == "paused":
                self.emit_resumed(name)
            elif update or phase == "ready":
                update = True
                self.emit_update_started(name)
            else:
                self.emit_started(name)
        elif new == "queued" and phase != "queued":
            if phase == "ready":
                update = True
                self.emit_update_queued(name)
            else:
                self.emit_queued(name)

        return {"name": name, "phase": new, "update": update, "size": size, "still": still, "lib": info["lib"]}

    def scan_steam(self):
        current = self._read_steam()

        # 첫 스캔은 기준선만 저장 (이미 설치된 게임에 알림이 뜨지 않도록)
        if self.first:
            self.steam_known = {
                key: {"name": info["name"], "phase": self._phase_now(info), "update": False,
                      "size": info["size"], "still": 0, "lib": info["lib"]}
                for key, info in current.items()
            }
            return

        # 매니페스트가 사라진 항목: 받던 중이면 취소, 설치 완료였으면 삭제
        for key, prev in self.steam_known.items():
            if key in current:
                continue
            if prev["phase"] in ("queued", "downloading", "paused"):
                self.emit_cancelled(prev["name"])
            elif prev["phase"] == "ready" and prev.get("lib") and Path(prev["lib"]).is_dir():
                # 라이브러리 폴더가 그대로 있을 때만 삭제로 본다 (외장 드라이브를 뺀 경우 제외)
                self.record("uninstalled", prev["name"])

        known = {}
        for key, info in current.items():
            prev = self.steam_known.get(key)
            if prev is None:
                phase = self._phase_now(info)
                self._emit_new(info["name"], phase)
                known[key] = {"name": info["name"], "phase": phase, "update": False,
                              "size": info["size"], "still": 0, "lib": info["lib"]}
                continue
            known[key] = self._step(info["name"], info, prev)
        self.steam_known = known

    # ---------- 로블록스 / 마인크래프트 (폴더 기반) ----------
    def scan_folders(self):
        targets = {
            "Roblox": self.cfg.get("roblox_watch", ""),
            "Minecraft": self.cfg.get("minecraft_watch", ""),
        }
        for game, path in targets.items():
            if not path or not os.path.isdir(path):
                continue
            mail = game == "Minecraft"     # 로블록스 캐시 폴더는 게임 설치/삭제가 아니라서 이메일 기록 제외
            seen = self.folder_seen.setdefault(game, {})
            with os.scandir(path) as it:
                entries = list(it)
            present = set()
            for entry in entries:
                name = entry.name
                if name.lower().endswith(PARTIAL_EXT):
                    continue
                present.add(name)
                size = dir_size(entry.path)
                label_name = name if entry.is_dir() else Path(name).stem
                label = f"{game} {label_name}"
                rec = seen.get(name)
                if rec is None:
                    ready = self.first
                    seen[name] = {"size": size, "stable": 0, "ready": ready, "label": label}
                    if not ready:
                        self.emit_queued(label)
                elif not rec["ready"]:
                    if size == rec["size"]:
                        rec["stable"] += 1
                        if rec["stable"] >= 2:      # 약 10초 동안 크기 변화가 없으면 완료로 간주
                            rec["ready"] = True
                            self.emit_ready(label)
                            if mail:
                                self.record("installed", label)
                    else:
                        rec["size"] = size
                        rec["stable"] = 0
            for name in [n for n in seen if n not in present]:
                rec = seen.pop(name)
                if rec["ready"] and mail:
                    self.record("uninstalled", rec["label"])
