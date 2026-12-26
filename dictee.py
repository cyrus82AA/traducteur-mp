"""Dictée vocale persane / française pour Windows.

Fonctionnement :
  1. Lance `python dictee.py` (l'application reste ouverte, en avant-plan).
  2. Clique dans le champ où tu veux écrire.
  3. Appuie sur le raccourci global (Win+Alt+H par défaut), parle, puis
     rappuie sur le raccourci : le texte est transcrit et collé sur place.

Configure ta clé API (Mistral, OpenAI ou Gemini) via le bouton « Réglages ».
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk

import config as config_module
from audio import Recorder
from config import Config
from hotkey import HotkeyListener
from providers import transcribe
from paste import paste_text

LANGUAGE_LABELS = {
    "auto": "Détection automatique",
    "fa": "فارسی (persan)",
    "fr": "Français",
}
PROVIDER_LABELS = {
    "mistral": "Mistral (Voxtral)",
    "openai": "OpenAI (Whisper)",
    "gemini": "Gemini",
}

IDLE = "idle"
RECORDING = "recording"
BUSY = "busy"


class DictationApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.config = config_module.load_config()
        self.state = IDLE
        self.recorder = Recorder()
        self.listener: HotkeyListener | None = None

        root.title("Dictée — فارسی / Français")
        root.geometry("460x200")
        root.attributes("-topmost", True)
        root.protocol("WM_DELETE_WINDOW", self.quit)

        self.status_var = tk.StringVar()
        self.info_var = tk.StringVar()
        ttk.Label(
            root, textvariable=self.status_var, wraplength=430, font=("Segoe UI", 11)
        ).pack(pady=(18, 6), padx=10)
        ttk.Label(root, textvariable=self.info_var, foreground="#555555").pack()

        buttons = ttk.Frame(root)
        buttons.pack(pady=14)
        ttk.Button(buttons, text="Réglages", command=self.open_settings).pack(
            side=tk.LEFT, padx=6
        )
        ttk.Button(buttons, text="Quitter", command=self.quit).pack(
            side=tk.LEFT, padx=6
        )

        self.refresh_info()
        self.start_listener()
        errors = self.config.validate()
        if errors:
            self.set_status("⚠ " + errors[0] + " — clique sur « Réglages ».")
        else:
            self.set_status(
                f"Prêt. Appuie sur {self.config.hotkey} pour dicter."
            )

    # ---- interface -------------------------------------------------------

    def set_status(self, message: str) -> None:
        self.status_var.set(message)

    def refresh_info(self) -> None:
        provider = PROVIDER_LABELS.get(self.config.provider, self.config.provider)
        language = LANGUAGE_LABELS.get(self.config.language, self.config.language)
        self.info_var.set(
            f"{provider} · {language} · raccourci : {self.config.hotkey}"
        )

    # ---- raccourci global --------------------------------------------------

    def start_listener(self) -> None:
        self.stop_listener()
        self.listener = HotkeyListener(
            self.config.hotkey,
            on_pressed=lambda: self.root.after(0, self.toggle_recording),
            on_error=lambda msg: self.root.after(0, self.set_status, f"⚠ {msg}"),
        )
        self.listener.start()

    def stop_listener(self) -> None:
        if self.listener is not None:
            self.listener.stop()
            self.listener = None

    # ---- dictée ------------------------------------------------------------

    def toggle_recording(self) -> None:
        if self.state == IDLE:
            errors = self.config.validate()
            if errors:
                self.set_status("⚠ " + errors[0] + " — clique sur « Réglages ».")
                return
            try:
                self.recorder.start()
            except Exception as exc:
                self.set_status(f"⚠ Micro inaccessible : {exc}")
                return
            self.state = RECORDING
            self.set_status(
                f"● Enregistrement… parle, puis rappuie sur "
                f"{self.config.hotkey} pour terminer."
            )
        elif self.state == RECORDING:
            self.state = BUSY
            self.set_status("Transcription en cours…")
            threading.Thread(target=self._finish_dictation, daemon=True).start()

    def _finish_dictation(self) -> None:
        try:
            wav = self.recorder.stop()
            text = transcribe(
                self.config.provider,
                wav,
                self.config.api_key(),
                self.config.language,
            )
            paste_text(text)
        except Exception as exc:
            self.root.after(0, self._on_dictation_error, str(exc))
            return
        self.root.after(0, self._on_dictation_done, text)

    def _on_dictation_done(self, text: str) -> None:
        self.state = IDLE
        preview = text if len(text) <= 80 else text[:80] + "…"
        self.set_status(f"✅ Texte collé : « {preview} »")

    def _on_dictation_error(self, message: str) -> None:
        self.state = IDLE
        self.set_status(f"⚠ {message}")

    # ---- réglages ----------------------------------------------------------

    def open_settings(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("Réglages")
        window.geometry("440x300")
        window.transient(self.root)
        window.grab_set()

        provider_var = tk.StringVar(value=self.config.provider)
        language_var = tk.StringVar(value=self.config.language)
        hotkey_var = tk.StringVar(value=self.config.hotkey)
        key_vars = {
            name: tk.StringVar(value=self.config.api_keys.get(name, ""))
            for name in config_module.PROVIDERS
        }

        form = ttk.Frame(window, padding=12)
        form.pack(fill=tk.BOTH, expand=True)

        ttk.Label(form, text="Fournisseur API").grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            form,
            textvariable=provider_var,
            values=list(config_module.PROVIDERS),
            state="readonly",
            width=20,
        ).grid(row=0, column=1, sticky="w", pady=4)

        for row, name in enumerate(config_module.PROVIDERS, start=1):
            ttk.Label(form, text=f"Clé API {PROVIDER_LABELS[name]}").grid(
                row=row, column=0, sticky="w"
            )
            ttk.Entry(form, textvariable=key_vars[name], width=32, show="•").grid(
                row=row, column=1, sticky="w", pady=4
            )

        ttk.Label(form, text="Langue").grid(row=4, column=0, sticky="w")
        ttk.Combobox(
            form,
            textvariable=language_var,
            values=list(config_module.LANGUAGES),
            state="readonly",
            width=20,
        ).grid(row=4, column=1, sticky="w", pady=4)

        ttk.Label(form, text="Raccourci global").grid(row=5, column=0, sticky="w")
        ttk.Entry(form, textvariable=hotkey_var, width=32).grid(
            row=5, column=1, sticky="w", pady=4
        )
        ttk.Label(
            form,
            text="Ex. win+alt+h, ctrl+shift+d. Win+H est réservé par Windows.",
            foreground="#555555",
        ).grid(row=6, column=0, columnspan=2, sticky="w")

        def save() -> None:
            self.config.provider = provider_var.get()
            self.config.language = language_var.get()
            self.config.hotkey = hotkey_var.get().strip().lower()
            self.config.api_keys = {
                name: var.get().strip() for name, var in key_vars.items()
            }
            errors = self.config.validate()
            if self.config.provider not in config_module.PROVIDERS:
                messagebox.showerror("Réglages", errors[0], parent=window)
                return
            try:
                path = config_module.save_config(self.config)
            except OSError as exc:
                messagebox.showerror("Réglages", str(exc), parent=window)
                return
            self.refresh_info()
            self.start_listener()
            self.state = IDLE
            remaining = self.config.validate()
            if remaining:
                self.set_status("⚠ " + remaining[0])
            else:
                self.set_status(
                    f"Prêt. Appuie sur {self.config.hotkey} pour dicter."
                )
            window.destroy()

        ttk.Button(form, text="Enregistrer", command=save).grid(
            row=7, column=0, columnspan=2, pady=14
        )

    # ---- fermeture -----------------------------------------------------------

    def quit(self) -> None:
        self.stop_listener()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    DictationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
