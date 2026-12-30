import sys
import tkinter as tk

import winlock
from config import FONT_FAMILY, log, resource_dir
from i18n import fmt_clock, fmt_tod, t
from sounds import play_sound

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:  # Pillow가 없으면 잠금 화면을 만들 수 없다
    Image = None

# 디자인 기준 좌표 (1920x1080). 실제 화면 크기에 맞게 확대/축소해서 배치한다.
REF_W, REF_H = 1920, 1080
BOX = (619, 438, 1257, 763)          # 남은 시간을 보여주는 네모 칸
BOX_COLOR = "#C8CCD9"
DARK = "#1F2937"
MID = "#374151"


def _metrics(root):
    if sys.platform == "win32":
        import ctypes
        u = ctypes.windll.user32
        return {"vx": u.GetSystemMetrics(76), "vy": u.GetSystemMetrics(77),
                "vw": u.GetSystemMetrics(78), "vh": u.GetSystemMetrics(79),
                "pw": u.GetSystemMetrics(0), "ph": u.GetSystemMetrics(1)}
    w, h = root.winfo_screenwidth(), root.winfo_screenheight()
    return {"vx": 0, "vy": 0, "vw": w, "vh": h, "pw": w, "ph": h}


def _cover(img, w, h):
    """비율을 유지하면서 w x h 를 꽉 채우도록 자른다."""
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def _fallback(w, h):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    horizon = int(h * 0.3)
    for y in range(h):
        if y < horizon:
            k = y / horizon
            c = (int(190 + 50 * k), int(205 + 25 * k), int(235 - 10 * k))
        else:
            k = (y - horizon) / (h - horizon)
            c = (int(120 - 60 * k), int(150 - 40 * k), int(55 - 20 * k))
        d.line([(0, y), (w, y)], fill=c)
    return img


def _background(pw, ph):
    """assets/lock_bg.jpg 를 배경으로 쓴다 (원하는 사진으로 바꿔도 됨). 없으면 단순한 풍경을 그린다."""
    try:
        ref = _cover(Image.open(resource_dir() / "assets" / "lock_bg.jpg").convert("RGB"), REF_W, REF_H)
    except Exception as e:
        log(f"lock background fallback: {e!r}")
        ref = _fallback(REF_W, REF_H)
    s = max(pw / REF_W, ph / REF_H)
    bw, bh = round(REF_W * s), round(REF_H * s)
    big = ref.resize((bw, bh), Image.LANCZOS)
    left, top = (bw - pw) // 2, (bh - ph) // 2
    return big.crop((left, top, left + pw, top + ph)), s, left, top


class LockScreen:
    """쉬는 시간 동안 화면 전체를 덮는다. 남은 시간은 remaining_fn()이 알려주고, None이면 스스로 닫힌다."""

    def __init__(self, root, remaining_fn):
        self.root = root
        self.remaining_fn = remaining_fn
        self.win = None
        self.canvas = None
        self.blocker = None
        self._armed = False
        self._photo = None

    @property
    def active(self):
        return self.win is not None

    def show(self, until):
        if self.win is not None:
            return
        try:
            self._build(until)
        except Exception as e:     # 화면을 못 만들면 키도 막지 않는다
            log(f"lock build failed: {e!r}")
            self.hide()
            return
        try:
            winlock.apply_policies()
            rem = self.remaining_fn() or 0
            self.blocker = winlock.KeyBlocker(max_seconds=rem + 120)
            self.blocker.start()
        except Exception as e:
            log(f"lock hooks failed: {e!r}")
        self._tick()

    def _build(self, until):
        m = _metrics(self.root)
        win = tk.Toplevel(self.root)
        self.win = win
        win.overrideredirect(True)
        win.configure(bg="black")
        win.geometry(f"{m['vw']}x{m['vh']}+{m['vx']}+{m['vy']}")
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", lambda: None)

        canvas = tk.Canvas(win, width=m["vw"], height=m["vh"], bg="black", highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)
        self.canvas = canvas

        bg, s, left, top = _background(m["pw"], m["ph"])
        self._photo = ImageTk.PhotoImage(bg)
        canvas.create_image(-m["vx"], -m["vy"], anchor="nw", image=self._photo)

        def X(x):
            return -m["vx"] + x * s - left

        def Y(y):
            return -m["vy"] + y * s - top

        def text(x, y, msg, size, bold=False, fill="#111827"):
            return canvas.create_text(X(x), Y(y), text=msg, fill=fill,
                                      font=(FONT_FAMILY, -max(10, int(size * s)), "bold" if bold else "normal"))

        text(960, 34, "Plync", 30, True)
        text(960, 200, t("lock_title"), 58, True)
        text(960, 276, t("lock_sub"), 34)
        text(944, 405, t("lock_until"), 40, True, "white")

        x0, y0, x1, y1 = BOX
        canvas.create_rectangle(X(x0), Y(y0), X(x1), Y(y1), fill=BOX_COLOR, outline=BOX_COLOR)
        self._time_item = text(938, 540, "--:--", 96, True, DARK)
        text(938, 640, t("lock_unlock_at", time=fmt_tod(until)), 30, False, MID)

        self._btn = tk.Button(win, text=t("lock_shutdown"), command=self._shutdown, bd=0, relief="flat",
                              font=(FONT_FAMILY, -max(12, int(26 * s)), "bold"), bg=MID, fg="white",
                              activebackground=DARK, activeforeground="white", cursor="hand2")
        canvas.create_window(X(938), Y(706), window=self._btn, width=int(360 * s), height=int(62 * s))

    def _tick(self):
        win = self.win
        if win is None:
            return
        rem = self.remaining_fn()
        if rem is None:         # 쉬는 시간이 끝났다
            self.hide()
            return
        try:
            self.canvas.itemconfig(self._time_item, text=fmt_clock(rem))
            win.lift()
            win.attributes("-topmost", True)
            win.focus_force()
        except tk.TclError:
            pass
        win.after(400, self._tick)

    def _shutdown(self):
        play_sound("click")
        if not self._armed:     # 실수로 누르지 않도록 한 번 더 눌러야 종료
            self._armed = True
            self._btn.config(text=t("lock_shutdown_ok"), bg="#B91C1C")
            self.win.after(4000, self._disarm)
            return
        winlock.shutdown_pc()

    def _disarm(self):
        self._armed = False
        try:
            self._btn.config(text=t("lock_shutdown"), bg=MID)
        except (tk.TclError, AttributeError):
            pass

    def hide(self):
        win, self.win = self.win, None
        try:
            if win is not None:
                win.destroy()
        except tk.TclError:
            pass
        finally:
            if self.blocker:
                self.blocker.stop()
                self.blocker = None
            winlock.restore_policies()
            self._armed = False
