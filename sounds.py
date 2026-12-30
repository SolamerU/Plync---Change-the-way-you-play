"""
효과음 재생.
- pygame-ce가 설치돼 있으면 mp3, ogg, wav, flac 등을 재생한다.
- 없으면 Windows 기본 기능(MCI)으로 mp3, wav 등만 재생한다.
"""
import ctypes
import shutil
import sys
import time
from pathlib import Path

from config import CUSTOM_SOUND_DIR, log, resource_dir, save_config

SLOTS = ("click", "back", "error", "notify", "start", "keypad")
DEFAULT_FILES = {
    "click": "interface_click.mp3",          # 버튼 클릭
    "back": "interface_Back.mp3",            # 뒤로 가기, 취소, 지움
    "error": "Error.mp3",                    # 오류, 용량 부족, 다운로드 정지
    "notify": "notification.mp3",            # 나머지 알림
    "start": "Start_download.mp3",           # 다운로드 시작, 재개
    "keypad": "System_Tray_off_password.mp3",  # 트레이 종료 키패드 입력
}
ALIASES = {"tray_password": "keypad"}
MCI_EXTS = (".mp3", ".wav", ".wma", ".m4a", ".aac")
PICK_PATTERN = "*.mp3 *.ogg *.wav *.flac *.wma *.m4a *.aac"

_cfg = None
_pg = None
_cache = {}


def init(cfg):
    global _cfg, _pg
    _cfg = cfg
    try:
        import pygame
        pygame.mixer.init()
        _pg = pygame
    except Exception as e:
        _pg = None
        log(f"pygame unavailable, using MCI fallback: {e!r}")


def has_pygame():
    return _pg is not None


def custom_file(slot):
    path = ((_cfg or {}).get("custom_sounds") or {}).get(slot)
    return Path(path) if path and Path(path).is_file() else None


def _path_for(slot):
    custom = custom_file(slot)
    if custom:
        return custom
    p = resource_dir() / "sounds" / DEFAULT_FILES[slot]
    return p if p.is_file() else None


def play_sound(slot):
    slot = ALIASES.get(slot, slot)
    if _cfg is None or slot not in DEFAULT_FILES or not _cfg.get("sound_enabled", True):
        return
    path = _path_for(slot)
    if path is None:
        log(f"sound not found: {slot}")
        return
    if _pg is not None:
        try:
            snd = _cache.get(str(path))
            if snd is None:
                snd = _pg.mixer.Sound(str(path))
                _cache[str(path)] = snd
            snd.play()
            return
        except Exception as e:
            log(f"pygame play failed ({path.name}): {e!r}")
    _play_mci(path, slot)


def _play_mci(path, slot):
    if sys.platform != "win32":
        return
    if path.suffix.lower() not in MCI_EXTS:
        log(f"format not supported without pygame-ce: {path.name}")
        return
    alias = f"plync_{slot}"
    mci = ctypes.windll.winmm.mciSendStringW
    mci(f"close {alias}", None, 0, None)       # 연속으로 눌러도 처음부터 다시 재생
    mci(f'open "{path}" type mpegvideo alias {alias}', None, 0, None)
    mci(f"play {alias}", None, 0, None)


def _drop_old(slot):
    old = ((_cfg or {}).get("custom_sounds") or {}).get(slot)
    if old:
        try:
            Path(old).unlink()
        except OSError:
            pass


def set_custom(slot, src):
    """고른 파일을 앱 폴더로 복사해서 쓴다 (원본을 지우거나 옮겨도 소리가 유지됨)."""
    src = Path(src)
    CUSTOM_SOUND_DIR.mkdir(parents=True, exist_ok=True)
    dest = CUSTOM_SOUND_DIR / f"{slot}_{int(time.time())}{src.suffix.lower()}"
    shutil.copy2(src, dest)
    _drop_old(slot)
    _cfg.setdefault("custom_sounds", {})[slot] = str(dest)
    save_config(_cfg)
    _cache.clear()


def clear_custom(slot):
    _drop_old(slot)
    (_cfg.get("custom_sounds") or {}).pop(slot, None)
    save_config(_cfg)
    _cache.clear()
