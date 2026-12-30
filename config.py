import base64
import hashlib
import hmac
import json
import os
import secrets
import sys
import threading
from datetime import datetime
from pathlib import Path

APP_NAME = "Plync"
LEGACY_NAME = "GameGuard"      # 예전 이름 (설정 이전용)
FONT_FAMILY = "Noto Sans KR"
EXIT_PIN_LEN = 6               # 트레이 종료 비밀번호 자릿수

_ROAMING = Path(os.environ.get("APPDATA", str(Path.home())))
APP_DIR = _ROAMING / APP_NAME
APP_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_PATH = APP_DIR / "config.json"
LOG_PATH = APP_DIR / "log.txt"
PENDING_MAIL_PATH = APP_DIR / "pending_mail.json"
POLICY_BACKUP_PATH = APP_DIR / "policy_backup.json"
CUSTOM_SOUND_DIR = APP_DIR / "sounds"

# 프로세스 이름(exe)으로 감시할 게임
GAME_PROCESSES = {
    "Roblox": ["RobloxPlayerBeta.exe"],
    "Minecraft": ["Minecraft.Windows.exe"],
}

DEFAULTS = {
    "language": "ko",
    "setup_done": False,
    "exit_pw": "",                 # 트레이 종료 비밀번호 (해시)
    "reset_pw": "",                # 초기 설정 다시 하기 비밀번호 (해시)
    "email_enabled": False,
    "email_to": "",
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_user": "",
    "smtp_pass": "",               # Windows DPAPI로 암호화해서 저장
    "inventory_sent": False,
    "max_play_min": 120,           # 한 번에 설정할 수 있는 최대 게임 시간
    "min_rest_min": 10,            # 최소 쉬는 시간
    "rest_until": "",              # 쉬는 시간 중 재시작해도 이어지도록 저장
    "sound_enabled": True,
    "custom_sounds": {},
    "pause_idle_min": 5,
    "warn_interval_min": 60,
    "storage_threshold_gb": 5,
    "storage_drives": ["C:\\"],
    "steam_libraries": [],
    "extra_game_processes": [],
    "roblox_watch": os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "Downloads"),
    "minecraft_watch": os.path.join(os.environ.get("APPDATA", ""), ".minecraft", "versions"),
    "autostart": False,
}

# GameGuard 시절 설정에서 가져올 항목 (비밀번호 등은 가져오지 않고 초기 설정을 새로 한다)
MIGRATE_KEYS = ("warn_interval_min", "storage_threshold_gb", "storage_drives", "steam_libraries",
                "extra_game_processes", "roblox_watch", "minecraft_watch", "autostart", "pause_idle_min")

_cfg_lock = threading.Lock()


def resource_dir() -> Path:
    # PyInstaller로 묶었을 때도 번들 리소스(폰트, 소리, 이미지)를 찾도록 처리
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def now() -> datetime:
    return datetime.now()


def log(msg: str) -> None:
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"{now():%Y-%m-%d %H:%M:%S} {msg}\n")
    except OSError:
        pass


def load_config() -> dict:
    cfg = json.loads(json.dumps(DEFAULTS))  # 기본값 깊은 복사
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except (OSError, ValueError) as e:
            log(f"config load failed: {e!r}")
    else:
        legacy = _ROAMING / LEGACY_NAME / "config.json"
        if legacy.exists():
            try:
                old = json.loads(legacy.read_text(encoding="utf-8"))
                cfg.update({k: v for k, v in old.items() if k in MIGRATE_KEYS})
            except (OSError, ValueError) as e:
                log(f"legacy config load failed: {e!r}")
    return cfg


def save_config(cfg: dict) -> None:
    with _cfg_lock:
        data = json.dumps(dict(cfg), ensure_ascii=False, indent=2)
        tmp = CONFIG_PATH.with_suffix(".tmp")
        tmp.write_text(data, encoding="utf-8")
        tmp.replace(CONFIG_PATH)


# ---------- 비밀번호 (평문으로 저장하지 않는다) ----------
def hash_secret(secret: str) -> str:
    salt = secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt.encode(), 120_000).hex()
    return f"{salt}${digest}"


def check_secret(secret: str, record: str) -> bool:
    try:
        salt, digest = record.split("$", 1)
    except (ValueError, AttributeError):
        return False
    test = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt.encode(), 120_000).hex()
    return hmac.compare_digest(test, digest)


# ---------- Windows DPAPI (SMTP 앱 비밀번호 보호) ----------
def _blob_types():
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    return ctypes, BLOB


def protect(text: str) -> str:
    if not text:
        return ""
    data = text.encode("utf-8")
    if sys.platform != "win32":
        return "plain:" + base64.b64encode(data).decode()
    ctypes, BLOB = _blob_types()
    buf = ctypes.create_string_buffer(data, len(data))
    src = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    dst = BLOB()
    if not ctypes.windll.crypt32.CryptProtectData(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(dst)):
        raise OSError("CryptProtectData failed")
    try:
        raw = ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(dst.pbData)
    return "dpapi:" + base64.b64encode(raw).decode()


def unprotect(token: str) -> str:
    if not token:
        return ""
    kind, _, b64 = token.partition(":")
    raw = base64.b64decode(b64)
    if kind == "plain":
        return raw.decode("utf-8")
    ctypes, BLOB = _blob_types()
    buf = ctypes.create_string_buffer(raw, len(raw))
    src = BLOB(len(raw), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    dst = BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(dst)):
        raise OSError("CryptUnprotectData failed")
    try:
        return ctypes.string_at(dst.pbData, dst.cbData).decode("utf-8")
    finally:
        ctypes.windll.kernel32.LocalFree(dst.pbData)


def mask_email(addr: str) -> str:
    name, _, domain = addr.partition("@")
    if not domain:
        return addr
    return (name[:2] + "***") + "@" + domain


# ---------- 폰트 / 자동 실행 ----------
def load_fonts() -> None:
    """fonts/ 폴더의 Noto Sans KR 파일을 이 프로세스에서만 쓰도록 등록 (설치 불필요)."""
    if sys.platform != "win32":
        return
    import ctypes

    font_dir = resource_dir() / "fonts"
    if not font_dir.is_dir():
        return
    FR_PRIVATE = 0x10
    for font in list(font_dir.glob("*.otf")) + list(font_dir.glob("*.ttf")):
        ctypes.windll.gdi32.AddFontResourceExW(str(font), FR_PRIVATE, 0)


def set_autostart(enabled: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg

    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run",
                         0, winreg.KEY_SET_VALUE)
    try:
        try:
            winreg.DeleteValue(key, LEGACY_NAME)   # 예전 이름으로 등록된 항목 정리
        except FileNotFoundError:
            pass
        if enabled:
            frozen = getattr(sys, "frozen", False)
            exe = sys.executable
            if not frozen:
                exe = exe.replace("python.exe", "pythonw.exe")
            script = "" if frozen else f' "{Path(__file__).resolve().parent / "main.py"}"'
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{exe}"{script} --background')
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
    finally:
        winreg.CloseKey(key)
