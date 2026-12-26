"""Coller du texte Unicode dans la fenêtre active sous Windows.

Le texte passe par le presse-papiers (CF_UNICODETEXT) puis Ctrl+V simulé :
c'est la seule méthode fiable pour du persan ou tout autre texte non ASCII,
SendKeys ne gérant pas l'Unicode.
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
VK_CONTROL = 0x11
VK_V = 0x56
KEYEVENTF_KEYUP = 0x0002


def copy_to_clipboard(text: str) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    data = text.encode("utf-16-le") + b"\x00\x00"
    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not handle:
        raise RuntimeError("GlobalAlloc a échoué")
    try:
        locked = kernel32.GlobalLock(handle)
        ctypes.memmove(locked, data, len(data))
        kernel32.GlobalUnlock(handle)
        if not user32.OpenClipboard(None):
            raise RuntimeError("Impossible d'ouvrir le presse-papiers")
        try:
            user32.EmptyClipboard()
            if not user32.SetClipboardData(CF_UNICODETEXT, handle):
                raise RuntimeError("Impossible d'écrire dans le presse-papiers")
        finally:
            user32.CloseClipboard()
    except Exception:
        kernel32.GlobalFree(handle)
        raise


def _send_ctrl_v() -> None:
    user32 = ctypes.windll.user32
    user32.keybd_event(VK_CONTROL, 0, 0, 0)
    user32.keybd_event(VK_V, 0, 0, 0)
    user32.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
    user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)


def paste_text(text: str, settle_delay: float = 0.15) -> None:
    """Copie `text` puis le colle avec Ctrl+V dans la fenêtre active."""
    copy_to_clipboard(text)
    time.sleep(settle_delay)
    _send_ctrl_v()
