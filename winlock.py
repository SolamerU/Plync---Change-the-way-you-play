"""
쉬는 시간 잠금에 쓰는 Windows 전용 기능 (tkinter 없음).

- KeyBlocker     : 모든 키 입력을 막는다 (Win 키, Alt+Tab, Win+E, Ctrl+Esc 등 전부)
- apply/restore  : 작업 관리자, 화면 잠금(Win+L), 암호 변경, 종료/로그오프 메뉴를 잠깐 꺼둔다
- close_all_windows : 열려 있는 창에 '닫기'를 요청한다 (저장 안 한 문서가 바로 날아가지 않도록 정중하게)
- shutdown_pc    : 컴퓨터 종료

참고: Ctrl+Alt+Del 자체는 운영체제가 직접 처리해서 어떤 앱도 가로챌 수 없다.
      대신 그 화면의 항목(작업 관리자, 잠금, 로그오프, 종료 등)을 정책으로 꺼둔다.
"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time

from config import POLICY_BACKUP_PATH, log

IS_WIN = sys.platform == "win32"

if IS_WIN:
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    LRESULT = ctypes.c_ssize_t
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    user32.SetWindowsHookExW.restype = wintypes.HHOOK
    user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallNextHookEx.restype = LRESULT
    user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
    user32.UnhookWindowsHookEx.restype = wintypes.BOOL
    user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = ctypes.c_int
    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostThreadMessageW.restype = wintypes.BOOL
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD

    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetWindow.restype = wintypes.HWND
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL


class KeyBlocker:
    """저수준 키보드 훅으로 모든 키 입력을 삼킨다.

    안전장치: max_seconds가 지나면 (프로그램 오류로 해제가 안 되더라도) 키 입력을 다시 통과시킨다.
    """

    def __init__(self, max_seconds=3600):
        self._deadline = time.monotonic() + max_seconds
        self._tid = None
        self._hook = None
        self._proc = None
        self._thread = None
        self._ready = threading.Event()

    def start(self):
        if not IS_WIN:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._ready.wait(2)

    def stop(self):
        if IS_WIN and self._tid:
            user32.PostThreadMessageW(self._tid, 0x0012, 0, 0)   # WM_QUIT

    def _callback(self, n_code, w_param, l_param):
        if n_code == 0 and time.monotonic() < self._deadline:
            return 1    # 키 입력을 삼킨다
        return user32.CallNextHookEx(self._hook, n_code, w_param, l_param)

    def _run(self):
        self._tid = kernel32.GetCurrentThreadId()
        self._proc = HOOKPROC(self._callback)
        self._hook = user32.SetWindowsHookExW(13, self._proc, kernel32.GetModuleHandleW(None), 0)  # WH_KEYBOARD_LL
        if not self._hook:
            log(f"keyboard hook failed: {ctypes.get_last_error()}")
        self._ready.set()
        msg = wintypes.MSG()
        while self._hook and user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        if self._hook:
            user32.UnhookWindowsHookEx(self._hook)
            self._hook = None


# ---------- 정책 (현재 사용자 기준, 관리자 권한 불필요) ----------
_SYS = r"Software\Microsoft\Windows\CurrentVersion\Policies\System"
_EXP = r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"
POLICIES = [
    (_SYS, "DisableTaskMgr"),          # 작업 관리자
    (_SYS, "DisableLockWorkstation"),  # Win+L 화면 잠금
    (_SYS, "DisableChangePassword"),   # Ctrl+Alt+Del의 암호 변경
    (_EXP, "NoClose"),                 # 종료/다시 시작 메뉴
    (_EXP, "NoLogoff"),                # 로그오프 메뉴
]


def apply_policies():
    if not IS_WIN or POLICY_BACKUP_PATH.exists():   # 백업이 있으면 이미 적용된 상태
        return
    import winreg
    backup = {}
    for path, name in POLICIES:
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0,
                                 winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE)
        try:
            try:
                backup[f"{path}|{name}"] = winreg.QueryValueEx(key, name)[0]
            except FileNotFoundError:
                backup[f"{path}|{name}"] = None
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, 1)
        finally:
            winreg.CloseKey(key)
    POLICY_BACKUP_PATH.write_text(json.dumps(backup), encoding="utf-8")


def restore_policies():
    """원래 값으로 되돌린다. 앱이 시작될 때도 한 번 호출해서 비정상 종료 뒤에도 복구한다."""
    if not IS_WIN or not POLICY_BACKUP_PATH.exists():
        return
    import winreg
    try:
        backup = json.loads(POLICY_BACKUP_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        backup = {}
    for path, name in POLICIES:
        original = backup.get(f"{path}|{name}")
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE)
            try:
                if original is None:
                    try:
                        winreg.DeleteValue(key, name)
                    except FileNotFoundError:
                        pass
                else:
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(original))
            finally:
                winreg.CloseKey(key)
        except OSError as e:
            log(f"policy restore failed ({name}): {e!r}")
    try:
        POLICY_BACKUP_PATH.unlink()
    except OSError:
        pass


# ---------- 창 닫기 / 종료 ----------
_SKIP_CLASSES = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow",
    "NotifyIconOverflowWindow", "TopLevelWindowForOverflowXamlIsland", "XamlExplorerHostIslandWindow",
}


def close_all_windows():
    """보이는 최상위 창에 WM_CLOSE를 보낸다. 앱이 '저장할까요?'를 물어볼 수 있어서 작업 내용이 바로 사라지지 않는다."""
    if not IS_WIN:
        return
    own = os.getpid()

    def cb(hwnd, _lparam):
        try:
            if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, 4):   # GW_OWNER
                return True
            if not (user32.GetWindowLongW(hwnd, -16) & 0x00C00000):             # WS_CAPTION
                return True
            if user32.GetWindowLongW(hwnd, -20) & 0x80:                         # WS_EX_TOOLWINDOW
                return True
            if user32.GetWindowTextLengthW(hwnd) == 0:
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == own:
                return True
            buf = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, buf, 256)
            if buf.value in _SKIP_CLASSES:
                return True
            user32.PostMessageW(hwnd, 0x0010, 0, 0)   # WM_CLOSE
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)


def shutdown_pc():
    if IS_WIN:
        subprocess.Popen(["shutdown", "/s", "/t", "0"], creationflags=0x08000000)   # CREATE_NO_WINDOW
