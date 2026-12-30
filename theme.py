import tkinter as tk

from config import FONT_FAMILY
from sounds import play_sound

PANEL = "#1B1E23"
CARD = "#262B33"
ENTRY_BG = "#14171B"
TEXT = "#F3F4F6"
SUB = "#A8B0BA"
ACCENT = "#3B82F6"
GOOD = "#22C55E"
BAD = "#EF4444"
WARN = "#F59E0B"
COLORS = {"info": ACCENT, "success": GOOD, "warn": WARN, "error": BAD}
HOVER = {ACCENT: "#2563EB", ENTRY_BG: "#22272E", CARD: "#343B47", BAD: "#DC2626",
         GOOD: "#16A34A", WARN: "#D97706"}


def F(size, bold=False):
    return (FONT_FAMILY, size, "bold") if bold else (FONT_FAMILY, size)


def bind_hover(widget, normal, hot=None):
    """마우스를 올리면 색이 바뀌고, 내려가면 원래 색으로 돌아간다."""
    hot = hot or HOVER.get(normal, normal)
    widget.bind("<Enter>", lambda _e: widget.config(bg=hot), add="+")
    widget.bind("<Leave>", lambda _e: widget.config(bg=normal), add="+")


def make_button(parent, text, cmd, kind="primary", sound=None, **kw):
    bg = {"primary": ACCENT, "secondary": ENTRY_BG, "card": CARD, "danger": BAD}[kind]
    snd = sound or ("back" if kind == "secondary" else "click")

    def run():
        play_sound(snd)
        cmd()

    btn = tk.Button(parent, text=text, command=run, font=F(10), bg=bg, fg="white",
                    activebackground=HOVER.get(bg, bg), activeforeground="white",
                    relief="flat", padx=12, pady=5, cursor="hand2", **kw)
    bind_hover(btn, bg)
    return btn


def make_entry(parent, default="", width=14, show=None, justify="left", var=None):
    e = tk.Entry(parent, width=width, font=F(11), bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT,
                 relief="flat", justify=justify, show=show or "", textvariable=var)
    if var is None and default:
        e.insert(0, default)
    return e


def label(parent, text, bg=CARD, fg=SUB, size=10, bold=False, **kw):
    return tk.Label(parent, text=text, font=F(size, bold), fg=fg, bg=bg, **kw)


def section(parent, title, padx=20, pady=6):
    frame = tk.Frame(parent, bg=CARD, padx=14, pady=12)
    frame.pack(fill="x", padx=padx, pady=pady)
    if title:
        label(frame, title, fg=TEXT, size=11, bold=True).pack(anchor="w", pady=(0, 8))
    return frame


def row(parent, bg=CARD):
    r = tk.Frame(parent, bg=bg)
    r.pack(fill="x", pady=4)
    return r


def center(win, w=None, h=None):
    win.update_idletasks()
    ww = w or win.winfo_reqwidth()
    hh = h or win.winfo_reqheight()
    x = (win.winfo_screenwidth() - ww) // 2
    y = (win.winfo_screenheight() - hh) // 2
    win.geometry(f"{ww}x{hh}+{x}+{y}" if (w and h) else f"+{x}+{y}")


def fade(win, start, end, steps=8, delay=18, on_done=None):
    """창 투명도를 start에서 end까지 부드럽게 바꾼다."""
    diff = (end - start) / steps

    def tick(i=1):
        try:
            win.attributes("-alpha", start + diff * i)
        except tk.TclError:
            return
        if i < steps:
            win.after(delay, lambda: tick(i + 1))
        elif on_done:
            on_done()

    tick()


def shake(win):
    """창을 좌우로 살짝 흔든다 (틀린 비밀번호 표시용)."""
    try:
        x, y = win.winfo_x(), win.winfo_y()
    except tk.TclError:
        return
    offsets = [-12, 12, -9, 9, -5, 5, 0]

    def step(i=0):
        if i >= len(offsets):
            return
        try:
            win.geometry(f"+{x + offsets[i]}+{y}")
        except tk.TclError:
            return
        win.after(35, lambda: step(i + 1))

    step()
