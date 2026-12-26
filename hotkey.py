"""Raccourci clavier global sous Windows (RegisterHotKey, sans dépendance).

Remarque : Windows 10/11 réserve déjà Win+H à la dictée vocale Microsoft.
Le raccourci par défaut est donc Win+Alt+H, modifiable dans les réglages.

L'enregistrement et la boucle de messages ont lieu dans le thread d'écoute :
avec un hwnd NULL, RegisterHotKey attache le raccourci au thread appelant.
"""

from __future__ import annotations

import ctypes
import threading
from ctypes import wintypes

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

_MODIFIERS = {
    "alt": MOD_ALT,
    "ctrl": MOD_CONTROL,
    "control": MOD_CONTROL,
    "shift": MOD_SHIFT,
    "win": MOD_WIN,
    "windows": MOD_WIN,
}


def _key_vk(key: str) -> int:
    if len(key) == 1 and key.isalnum():
        return ord(key.upper())
    if key.startswith("f") and key[1:].isdigit() and 1 <= int(key[1:]) <= 12:
        return 0x70 + int(key[1:]) - 1
    raise ValueError(f"Touche non supportée : {key}")


def parse_hotkey(hotkey: str) -> tuple[int, int]:
    parts = [part.strip() for part in hotkey.lower().split("+") if part.strip()]
    if len(parts) < 2:
        raise ValueError(f"Raccourci invalide : {hotkey!r} (ex. win+alt+h)")
    *mods, key = parts
    modifiers = MOD_NOREPEAT
    for mod in mods:
        if mod not in _MODIFIERS:
            raise ValueError(f"Modificateur inconnu : {mod}")
        modifiers |= _MODIFIERS[mod]
    return modifiers, _key_vk(key)


class HotkeyListener:
    """Écoute un raccourci global dans un thread dédié.

    on_pressed() est appelée à chaque pression du raccourci.
    on_error(message) est appelée si le raccourci ne peut pas être enregistré.
    """

    def __init__(self, hotkey: str, on_pressed, on_error=None):
        self.hotkey = hotkey
        self.on_pressed = on_pressed
        self.on_error = on_error or (lambda message: None)
        self._thread: threading.Thread | None = None
        self._running = False

    def start(self) -> None:
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        user32 = ctypes.windll.user32
        try:
            modifiers, vk = parse_hotkey(self.hotkey)
        except ValueError as exc:
            self.on_error(str(exc))
            return
        if not user32.RegisterHotKey(None, 1, modifiers, vk):
            self.on_error(
                f"Impossible d'enregistrer le raccourci {self.hotkey} : il est "
                "peut-être déjà utilisé par Windows ou une autre application. "
                "Choisis-en un autre dans les réglages."
            )
            return
        try:
            msg = wintypes.MSG()
            while self._running:
                result = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if result == -1:
                    self.on_error("Erreur dans la boucle du raccourci clavier")
                    break
                if result == 0:
                    break
                if msg.message == WM_HOTKEY:
                    self.on_pressed()
        finally:
            user32.UnregisterHotKey(None, 1)

    def stop(self) -> None:
        self._running = False
        if self._thread is not None and self._thread.ident is not None:
            ctypes.windll.user32.PostThreadMessageW(
                self._thread.ident, WM_QUIT, 0, 0
            )
