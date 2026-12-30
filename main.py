"""
Plync - 게임 플레이 시간 관리 · 쉬는 시간 잠금 · 다운로드 알림 · 저장공간 경고

실행:   python main.py               (창을 열고 시작)
        python main.py --background  (트레이에만 상주)
"""
import atexit
import ctypes
import os
import sys
import threading
import tkinter as tk

import pystray
from PIL import Image, ImageDraw

import sounds
import winlock
from config import APP_NAME, load_config, load_fonts, log, save_config, set_autostart
from downloads import DownloadWatcher
from i18n import set_lang, t
from lockscreen import LockScreen
from mailer import Mailer
from monitor import Monitor
from notifier import Bus
from setup import SetupWizard
from ui import Banner, MainWindow, Toasts, apply_default_fonts, ask_exit_password

_mutex = None  # 프로세스 종료 전까지 살아 있어야 하므로 전역에 보관


def ensure_single_instance():
    global _mutex
    if sys.platform != "win32":
        return True
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, f"{APP_NAME}_SingleInstance")
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def make_tray_image():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, 62, 62), fill=(59, 130, 246, 255))
    d.rectangle((22, 18, 42, 46), fill=(255, 255, 255, 255))
    d.rectangle((30, 18, 34, 46), fill=(59, 130, 246, 255))
    return img


def main():
    background = "--background" in sys.argv

    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)   # 고해상도 배율에서도 선명하게
        except Exception:
            pass

    if not ensure_single_instance():
        return

    load_fonts()
    cfg = load_config()
    set_lang(cfg.get("language", "ko"))
    sounds.init(cfg)
    winlock.restore_policies()                   # 지난번에 비정상 종료됐다면 잠금 정책을 되돌린다
    atexit.register(winlock.restore_policies)

    root = tk.Tk()
    root.withdraw()
    apply_default_fonts()

    # 첫 실행: 초기 설정을 마쳐야 앱이 시작된다
    if not cfg.get("setup_done"):
        wizard = SetupWizard(root, cfg)
        root.wait_window(wizard.win)
        if not cfg.get("setup_done"):
            return
        background = False

    if cfg.get("autostart"):                     # 실행 파일 위치가 바뀌었을 수 있어서 매번 다시 등록
        try:
            set_autostart(True)
        except OSError as e:
            log(f"autostart failed: {e!r}")

    bus = Bus()
    toasts = Toasts(root)
    banner = Banner(root)
    lockscreen = LockScreen(root, lambda: monitor.rest_remaining())
    mailer = Mailer(cfg)
    monitor = Monitor(cfg, bus, toasts.show, banner.show, lockscreen)
    downloads = DownloadWatcher(cfg, bus, toasts.show, mailer.record)

    hooks = {}
    window = MainWindow(root, cfg, monitor, hooks)

    def on_language():
        window.rebuild()

    def reset_setup():
        def done():
            set_lang(cfg.get("language", "ko"))
            window.rebuild()
        SetupWizard(root, cfg, on_done=done, reset=True)

    hooks.update(on_language=on_language, reset_setup=reset_setup)

    state = {}

    def shutdown():
        icon = state.get("icon")
        if icon:
            icon.stop()
        for worker in (monitor, downloads, mailer):
            worker.stop()
        winlock.restore_policies()
        try:
            root.destroy()
        except tk.TclError:
            pass
        os._exit(0)

    menu = pystray.Menu(
        pystray.MenuItem(lambda item: t("tray_open"), lambda icon, item: bus.post(window.show), default=True),
        pystray.MenuItem(lambda item: t("tray_exit"),
                         lambda icon, item: bus.post(ask_exit_password, root, cfg, shutdown)),
    )
    icon = pystray.Icon(APP_NAME, make_tray_image(), APP_NAME, menu)
    state["icon"] = icon
    threading.Thread(target=icon.run, daemon=True).start()

    def pump():
        bus.drain()
        root.after(150, pump)

    root.after(150, pump)
    mailer.start()
    monitor.start()
    downloads.start()

    # 처음 한 번: 지금 설치된 게임 목록을 이메일로 보낸다
    if cfg.get("email_enabled") and not cfg.get("inventory_sent"):
        mailer.record_inventory(downloads.steam_inventory())
        cfg["inventory_sent"] = True
        save_config(cfg)

    monitor.resume_rest()                        # 쉬는 시간 중에 껐다 켜도 잠금이 이어진다

    if background:
        toasts.show(t("bg_t"), t("bg_b"), duration=5000)
    else:
        window.show()

    root.mainloop()


if __name__ == "__main__":
    main()
