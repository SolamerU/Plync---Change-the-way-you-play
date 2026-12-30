import ctypes
import os
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog

import sounds
from config import (EXIT_PIN_LEN, FONT_FAMILY, check_secret, log, mask_email, save_config, set_autostart)
from i18n import LANGS, fmt_minutes, fmt_remaining, set_lang, t
from sounds import play_sound
from theme import (ACCENT, BAD, CARD, COLORS, ENTRY_BG, GOOD, HOVER, PANEL, SUB, TEXT, F, bind_hover,
                   center, fade, label, make_button, make_entry, row, section, shake)

MAX_TOASTS = 4


def open_storage_settings():
    try:
        os.startfile("ms-settings:storagesense")   # Windows 설정 > 저장소
    except (OSError, AttributeError) as e:
        log(f"open settings failed: {e!r}")


ACTIONS = {"storage": ("storage_btn", open_storage_settings)}


def apply_default_fonts():
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                 "TkCaptionFont", "TkSmallCaptionFont", "TkTooltipFont"):
        try:
            tkfont.nametofont(name).configure(family=FONT_FAMILY)
        except tk.TclError:
            pass


def work_area():
    """작업 표시줄을 제외한 화면 영역 (오른쪽 하단 알림 위치 계산용)."""
    if sys.platform != "win32":
        return 0, 0, 1920, 1040

    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    rect = RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
    return rect.left, rect.top, rect.right, rect.bottom


# ======================================================================
# 오른쪽 하단 알림 (슬라이드 인 / 아웃)
# ======================================================================
class Toasts:
    STEPS = 10
    DELAY = 14
    MARGIN = 16
    GAP = 10

    def __init__(self, root):
        self.root = root
        self.items = []

    def show(self, title, body="", kind="info", action=None, duration=8000, sound="notify"):
        play_sound(sound)
        accent = COLORS.get(kind, COLORS["info"])
        win = tk.Toplevel(self.root)
        win.withdraw()                      # 위치를 잡기 전까지 숨김 (깜빡임 방지)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=accent)
        item = {"win": win, "off": 0, "closing": False, "dead": False, "w": 0, "h": 0}

        card = tk.Frame(win, bg=PANEL, padx=16, pady=12)
        card.pack(fill="both", expand=True, padx=(5, 0))
        head = tk.Frame(card, bg=PANEL)
        head.pack(fill="x")
        label(head, title, bg=PANEL, fg=TEXT, size=11, bold=True, anchor="w", justify="left",
              wraplength=340).pack(side="left", fill="x", expand=True)
        close = label(head, "×", bg=PANEL, size=13, cursor="hand2")
        close.pack(side="right", padx=(10, 0))
        close.bind("<Button-1>", lambda _e: (play_sound("click"), self._close(item)))

        if body:
            label(card, body, bg=PANEL, anchor="w", justify="left", wraplength=340).pack(fill="x", pady=(4, 0))

        if action and action in ACTIONS:
            key, fn = ACTIONS[action]
            btn = tk.Button(card, text=t(key), command=lambda: (play_sound("click"), fn()), font=F(10),
                            bg=accent, fg="white", activebackground=accent, activeforeground="white",
                            relief="flat", padx=12, pady=4, cursor="hand2")
            btn.pack(anchor="e", pady=(10, 0))
            bind_hover(btn, accent, hot=HOVER.get(accent, accent))

        self.items.append(item)
        while len(self.items) > MAX_TOASTS:
            self._drop(self.items[0])
        win.update_idletasks()
        item["w"], item["h"] = win.winfo_reqwidth(), win.winfo_reqheight()
        item["off"] = item["w"] + self.MARGIN + 30      # 화면 오른쪽 밖에서 시작
        self._layout()
        win.deiconify()
        self._slide(item, 0)                            # 슬라이드 인
        if duration:
            win.after(duration, lambda: self._close(item))

    def _layout(self):
        _, _, right, bottom = work_area()
        y = bottom - self.MARGIN
        for it in reversed(self.items):
            y -= it["h"]
            x = right - it["w"] - self.MARGIN + it["off"]
            try:
                it["win"].geometry(f"{it['w']}x{it['h']}+{x}+{y}")
            except tk.TclError:
                pass
            y -= self.GAP

    def _slide(self, item, target, on_done=None):
        start = item["off"]
        step = [0]

        def tick():
            if item["dead"]:
                return
            step[0] += 1
            p = step[0] / self.STEPS
            ease = 1 - (1 - p) ** 3                      # 처음엔 빠르게, 끝에서 부드럽게
            item["off"] = int(start + (target - start) * ease)
            self._layout()
            if step[0] < self.STEPS:
                item["win"].after(self.DELAY, tick)
            elif on_done:
                on_done()

        tick()

    def _close(self, item):
        if item["closing"] or item["dead"]:
            return
        item["closing"] = True
        self._slide(item, item["w"] + self.MARGIN + 30, on_done=lambda: self._drop(item))   # 슬라이드 아웃

    def _drop(self, item):
        item["dead"] = True
        if item in self.items:
            self.items.remove(item)
        try:
            item["win"].destroy()
        except tk.TclError:
            pass
        self._layout()


# ======================================================================
# 화면 가운데 상단 안내 (쉬는 시간 N분 전) - 위에서 슬라이드 인 / 아웃
# ======================================================================
class Banner:
    STEPS = 12
    DELAY = 14

    def __init__(self, root):
        self.root = root
        self.win = None

    def show(self, text, kind="warn", duration=9000, sound="notify"):
        play_sound(sound)
        self._destroy()
        accent = COLORS.get(kind, COLORS["warn"])
        win = tk.Toplevel(self.root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=accent)
        sw = win.winfo_screenwidth()
        inner = tk.Frame(win, bg=PANEL, padx=32, pady=16)
        inner.pack(fill="both", expand=True, pady=(0, 4))
        label(inner, text, bg=PANEL, fg=TEXT, size=20, bold=True, justify="center",
              wraplength=int(sw * 0.7)).pack()
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x, rest_y = (sw - w) // 2, 24
        self.win = win
        win.geometry(f"{w}x{h}+{x}+{-h - 10}")
        win.deiconify()
        self._move(win, x, w, h, -h - 10, rest_y)         # 위에서 내려오기
        win.after(duration, lambda: self._leave(win, x, w, h, rest_y))

    def _move(self, win, x, w, h, y0, y1, on_done=None):
        step = [0]

        def tick():
            step[0] += 1
            p = step[0] / self.STEPS
            y = int(y0 + (y1 - y0) * (1 - (1 - p) ** 3))
            try:
                win.geometry(f"{w}x{h}+{x}+{y}")
            except tk.TclError:
                return
            if step[0] < self.STEPS:
                win.after(self.DELAY, tick)
            elif on_done:
                on_done()

        tick()

    def _leave(self, win, x, w, h, y):
        if win is not self.win:
            return
        self._move(win, x, w, h, y, -h - 10, on_done=self._destroy)    # 위로 올라가며 사라지기

    def _destroy(self):
        win, self.win = self.win, None
        try:
            if win is not None:
                win.destroy()
        except tk.TclError:
            pass


# ======================================================================
# 메인 창
# ======================================================================
class MainWindow:
    def __init__(self, root, cfg, monitor, hooks):
        self.root, self.cfg, self.monitor, self.hooks = root, cfg, monitor, hooks
        self.settings = None
        self.win = tk.Toplevel(root)
        self.win.geometry("480x640")
        self.win.configure(bg=PANEL)
        self.win.protocol("WM_DELETE_WINDOW", self.hide)   # 닫으면 트레이로 숨김
        self._build()
        self.win.withdraw()
        self._refresh()

    def rebuild(self):
        """언어를 바꿨을 때 화면 글자를 다시 그린다."""
        for child in self.win.winfo_children():
            child.destroy()
        self._build()

    def _build(self):
        w = self.win
        w.title("Plync")
        label(w, "Plync", bg=PANEL, fg=TEXT, size=20, bold=True).pack(anchor="w", padx=20, pady=(18, 0))
        label(w, t("tagline"), bg=PANEL).pack(anchor="w", padx=20, pady=(0, 8))

        st = section(w, t("sec_status"))
        self.timer_val = self._value_row(st, t("st_timer"))
        self.rest_val = self._value_row(st, t("st_rest"))

        max_play = int(self.cfg.get("max_play_min", 120))
        min_rest = int(self.cfg.get("min_rest_min", 10))
        ts = section(w, t("sec_timer"))
        r1 = row(ts)
        label(r1, t("lbl_play")).pack(side="left")
        self.play_entry = make_entry(r1, str(min(60, max_play)), width=7, justify="center")
        self.play_entry.pack(side="right", ipady=4)
        r2 = row(ts)
        label(r2, t("lbl_rest")).pack(side="left")
        self.rest_entry = make_entry(r2, str(max(10, min_rest)), width=7, justify="center")
        self.rest_entry.pack(side="right", ipady=4)
        r3 = row(ts)
        make_button(r3, t("btn_start"), self._start).pack(side="right")
        make_button(r3, t("btn_cancel"), self._cancel, kind="secondary").pack(side="right", padx=(0, 8))

        if self.cfg.get("email_enabled") and self.cfg.get("email_to"):
            label(w, t("mail_on", addr=mask_email(self.cfg["email_to"])), bg=PANEL, wraplength=440,
                  justify="left").pack(anchor="w", padx=20, pady=(8, 0))
        self.msg = label(w, "", bg=PANEL, wraplength=440, justify="left")
        self.msg.pack(anchor="w", padx=20, pady=(8, 0))
        make_button(w, t("btn_settings"), self._open_settings, kind="card").pack(anchor="e", padx=20, pady=(14, 0))

    def _value_row(self, parent, name):
        r = row(parent)
        label(r, name, width=12, anchor="w").pack(side="left")
        val = label(r, "-", fg=TEXT, bold=True, anchor="w")
        val.pack(side="left", fill="x", expand=True)
        return val

    def show(self):
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()

    def hide(self):
        self.win.withdraw()

    def _say(self, text, ok=False, error=False):
        if error:
            play_sound("error")
        self.msg.config(text=text, fg=GOOD if ok else (BAD if error else SUB))

    @staticmethod
    def _int(text):
        try:
            value = int(text.strip())
        except ValueError:
            return None
        return value if value >= 1 else None

    def _start(self):
        play, rest = self._int(self.play_entry.get()), self._int(self.rest_entry.get())
        if play is None or rest is None:
            return self._say(t("e_num"), error=True)
        err = self.monitor.start_game_timer(play, rest)
        if err:
            return self._say(err, error=True)
        self._say(t("m_started", play=fmt_minutes(play), rest=fmt_minutes(rest)), ok=True)

    def _cancel(self):
        self.monitor.cancel_game_timer()
        self._say(t("m_cancelled"))

    def _open_settings(self):
        if self.settings is not None:
            try:
                self.settings.win.lift()
                return
            except tk.TclError:
                self.settings = None
        self.settings = SettingsWindow(self.root, self.cfg, self.hooks)

    def _refresh(self):
        try:
            left = self.monitor.status()
            if left is not None:
                self.timer_val.config(text=t("st_left", left=fmt_remaining(left)), fg=ACCENT)
                self.rest_val.config(text=t("st_rest_after", len=fmt_minutes(self.monitor.rest_len)), fg=TEXT)
            else:
                self.timer_val.config(text=t("st_off"), fg=TEXT)
                self.rest_val.config(text="-", fg=TEXT)
        except tk.TclError:
            pass
        self.win.after(1000, self._refresh)


# ======================================================================
# 설정 창 (일반 / 소리 / 관리)
# ======================================================================
class SettingsWindow:
    def __init__(self, root, cfg, hooks):
        self.root, self.cfg, self.hooks = root, cfg, hooks
        self.tab = "general"
        self.win = tk.Toplevel(root)
        self.win.geometry("540x660")
        self.win.configure(bg=PANEL)
        self._build()

    def _build(self):
        w = self.win
        for child in w.winfo_children():
            child.destroy()
        w.title(t("set_title"))
        bar = tk.Frame(w, bg=PANEL)
        bar.pack(fill="x", padx=20, pady=(16, 6))
        for key, name in (("general", t("tab_general")), ("sound", t("tab_sound")), ("admin", t("tab_admin"))):
            kind = "primary" if self.tab == key else "secondary"
            make_button(bar, name, lambda k=key: self._switch(k), kind=kind, sound="click").pack(side="left", padx=(0, 8))
        {"general": self._general, "sound": self._sound, "admin": self._admin}[self.tab](w)
        self.msg = label(w, "", bg=PANEL, wraplength=500, justify="left")
        self.msg.pack(anchor="w", padx=20, pady=(8, 0))

    def _switch(self, tab):
        self.tab = tab
        self._build()

    def _say(self, text, ok=False, error=False):
        if error:
            play_sound("error")
        self.msg.config(text=text, fg=GOOD if ok else (BAD if error else SUB))

    # ----- 일반 -----
    def _general(self, w):
        lang = section(w, t("sec_lang"))
        self.lang_var = tk.StringVar(value=self.cfg.get("language", "ko"))
        box = tk.Frame(lang, bg=CARD)
        box.pack(fill="x")
        for code, name in LANGS:
            tk.Radiobutton(box, text=name, value=code, variable=self.lang_var, indicatoron=False,
                           command=self._on_lang, font=F(11), bg=ENTRY_BG, fg=TEXT, selectcolor=ACCENT,
                           activebackground=HOVER[ENTRY_BG], activeforeground=TEXT, relief="flat",
                           padx=14, pady=8, cursor="hand2").pack(side="left", padx=(0, 8))

        al = section(w, t("sec_alert"))
        self.warn_entry = self._labeled(al, t("lbl_warn"), str(self.cfg["warn_interval_min"]))
        self.thr_entry = self._labeled(al, t("lbl_thr"), str(self.cfg["storage_threshold_gb"]))
        self.drv_entry = self._labeled(al, t("lbl_drives"), ", ".join(self.cfg["storage_drives"]), width=16)
        self.auto_var = tk.BooleanVar(value=bool(self.cfg.get("autostart")))
        tk.Checkbutton(al, text=t("chk_auto"), variable=self.auto_var, font=F(10), fg=TEXT, bg=CARD,
                       selectcolor=ENTRY_BG, activebackground=CARD, activeforeground=TEXT
                       ).pack(anchor="w", pady=(6, 0))
        make_button(al, t("btn_save"), self._save_general).pack(anchor="e", pady=(10, 0))

    def _labeled(self, parent, text, value, width=8):
        r = row(parent)
        label(r, text).pack(side="left")
        e = make_entry(r, value, width=width, justify="center")
        e.pack(side="right", ipady=3)
        return e

    def _on_lang(self):
        code = self.lang_var.get()
        set_lang(code)
        self.cfg["language"] = code
        save_config(self.cfg)
        self.hooks["on_language"]()
        self._build()

    def _save_general(self):
        try:
            interval = int(self.warn_entry.get().strip())
            threshold = float(self.thr_entry.get().strip())
        except ValueError:
            return self._say(t("e_settings"), error=True)
        drives = [d.strip() for d in self.drv_entry.get().split(",") if d.strip()]
        if interval < 1 or threshold <= 0 or not drives:
            return self._say(t("e_settings"), error=True)
        self.cfg.update(warn_interval_min=interval, storage_threshold_gb=threshold, storage_drives=drives,
                        autostart=bool(self.auto_var.get()))
        save_config(self.cfg)
        try:
            set_autostart(self.cfg["autostart"])
        except OSError as e:
            log(f"autostart failed: {e!r}")
        self._say(t("saved"), ok=True)

    # ----- 소리 -----
    def _sound(self, w):
        box = section(w, t("sec_sound"))
        self.snd_var = tk.BooleanVar(value=bool(self.cfg.get("sound_enabled", True)))
        tk.Checkbutton(box, text=t("chk_sound"), variable=self.snd_var, command=self._toggle_sound, font=F(11),
                       fg=TEXT, bg=CARD, selectcolor=ENTRY_BG, activebackground=CARD, activeforeground=TEXT
                       ).pack(anchor="w", pady=(0, 8))
        for slot in sounds.SLOTS:
            r = row(box)
            label(r, t("snd_" + slot), fg=TEXT, width=20, anchor="w").pack(side="left")
            custom = sounds.custom_file(slot)
            label(r, (custom.name[:16] if custom else t("snd_default")), size=9).pack(side="left", padx=(4, 0))
            make_button(r, t("btn_reset"), lambda s=slot: self._snd_reset(s), kind="secondary").pack(side="right")
            make_button(r, t("btn_change"), lambda s=slot: self._snd_change(s), kind="card").pack(side="right", padx=6)

    def _toggle_sound(self):
        self.cfg["sound_enabled"] = bool(self.snd_var.get())
        save_config(self.cfg)
        play_sound("click")

    def _snd_change(self, slot):
        path = filedialog.askopenfilename(
            parent=self.win, title=t("snd_pick"),
            filetypes=[(t("snd_files"), sounds.PICK_PATTERN), ("*", "*.*")])
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        if ext not in sounds.MCI_EXTS and not sounds.has_pygame():
            return self._say(t("snd_need_pygame"), error=True)
        try:
            sounds.set_custom(slot, path)
        except OSError as e:
            return self._say(str(e), error=True)
        self._build()
        play_sound(slot)

    def _snd_reset(self, slot):
        sounds.clear_custom(slot)
        self._build()
        play_sound(slot)

    # ----- 관리 -----
    def _admin(self, w):
        box = section(w, t("tab_admin"))
        label(box, t("admin_hint"), wraplength=460, justify="left").pack(anchor="w", pady=(0, 10))
        make_button(box, t("admin_reset"), self._reset, kind="danger").pack(anchor="w")

    def _reset(self):
        ask_text_password(self.root, t("reset_prompt"),
                          lambda s: check_secret(s, self.cfg.get("reset_pw", "")),
                          self.hooks["reset_setup"])


# ======================================================================
# 비밀번호 입력창 (초기 설정 다시 하기)
# ======================================================================
def ask_text_password(root, title, verify, on_success):
    dlg = tk.Toplevel(root)
    dlg.withdraw()
    dlg.title("Plync")
    dlg.configure(bg=PANEL)
    dlg.resizable(False, False)
    dlg.attributes("-topmost", True)

    def close():
        play_sound("back")
        dlg.destroy()

    dlg.protocol("WM_DELETE_WINDOW", close)
    label(dlg, title, bg=PANEL, fg=TEXT, size=11, bold=True).pack(padx=28, pady=(22, 10))
    entry = make_entry(dlg, width=24, show="•", justify="center")
    entry.pack(padx=28, ipady=6)
    msg = label(dlg, "", bg=PANEL, fg=BAD)
    msg.pack(pady=(8, 0))

    def confirm(_e=None):
        if verify(entry.get()):
            play_sound("click")
            dlg.destroy()
            on_success()
        else:
            play_sound("error")
            msg.config(text=t("reset_wrong"))
            entry.delete(0, "end")
            shake(dlg)

    btns = tk.Frame(dlg, bg=PANEL)
    btns.pack(pady=(12, 20))
    make_button(btns, t("btn_ok"), confirm).pack(side="left", padx=6)
    make_button(btns, t("btn_cancel"), close, kind="secondary").pack(side="left", padx=6)
    entry.bind("<Return>", confirm)
    dlg.bind("<Escape>", lambda _e: close())
    center(dlg)
    dlg.deiconify()
    dlg.lift()
    dlg.focus_force()
    entry.focus_set()


# ======================================================================
# 트레이 '종료' 키패드 (열릴 때는 소리 없음, 누를 때 키 소리)
# ======================================================================
def ask_exit_password(root, cfg, on_success):
    n = EXIT_PIN_LEN
    record = cfg.get("exit_pw", "")
    buf = []

    dlg = tk.Toplevel(root)
    dlg.withdraw()
    dlg.title("Plync")
    dlg.configure(bg=PANEL)
    dlg.resizable(False, False)
    dlg.attributes("-topmost", True)

    def close():
        play_sound("back")
        fade(dlg, 1.0, 0.0, steps=5, on_done=dlg.destroy)

    dlg.protocol("WM_DELETE_WINDOW", close)
    label(dlg, t("exit_title", n=n), bg=PANEL, fg=TEXT, size=11, bold=True).pack(padx=24, pady=(20, 12))

    dots = tk.Canvas(dlg, width=n * 28, height=26, bg=PANEL, highlightthickness=0)
    dots.pack()
    ids = []
    for i in range(n):
        x = 14 + i * 28
        ids.append(dots.create_oval(x - 8, 6, x + 8, 22, outline=SUB, width=2, fill=PANEL))
    msg = label(dlg, "", bg=PANEL, fg=BAD)
    msg.pack(pady=(10, 4))

    def redraw():
        for i, oid in enumerate(ids):
            filled = i < len(buf)
            dots.itemconfig(oid, fill=ACCENT if filled else PANEL, outline=ACCENT if filled else SUB)

    def check():
        if not record or check_secret("".join(buf), record):
            dlg.destroy()
            on_success()
        else:
            play_sound("error")
            msg.config(text=t("exit_wrong"))
            buf.clear()
            redraw()
            shake(dlg)

    def press(d):
        if len(buf) < n:
            play_sound("keypad")                 # 키패드를 누를 때만 키 소리
            buf.append(d)
            msg.config(text="")
            redraw()
            if len(buf) == n:
                dlg.after(150, check)

    def backspace():
        if buf:
            play_sound("back")
            buf.pop()
            redraw()

    pad = tk.Frame(dlg, bg=PANEL)
    pad.pack(padx=24, pady=(8, 0))
    keys = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["del", "0", "cancel"]]
    for r, line in enumerate(keys):
        for c, key in enumerate(line):
            if key == "del":
                text, cmd, bg = t("key_del"), backspace, ENTRY_BG
            elif key == "cancel":
                text, cmd, bg = t("btn_cancel"), close, ENTRY_BG
            else:
                text, cmd, bg = key, (lambda d=key: press(d)), CARD
            btn = tk.Button(pad, text=text, command=cmd, font=F(14 if key.isdigit() else 11, True), bg=bg,
                            fg=TEXT, activebackground=ACCENT, activeforeground="white", relief="flat",
                            width=5, cursor="hand2")
            btn.grid(row=r, column=c, padx=5, pady=5, ipady=8)
            bind_hover(btn, bg)

    def on_key(e):
        if e.char and e.char in "0123456789":
            press(e.char)
        elif e.keysym == "BackSpace":
            backspace()
        elif e.keysym == "Escape":
            close()

    dlg.bind("<KeyPress>", on_key)
    center(dlg)
    dlg.attributes("-alpha", 0.0)
    dlg.deiconify()
    fade(dlg, 0.0, 1.0)
    dlg.lift()
    dlg.focus_force()
    try:
        dlg.grab_set()
    except tk.TclError:
        pass
