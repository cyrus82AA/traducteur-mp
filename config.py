r"""Gestion de la configuration de l'application de dictée.

La configuration est stockée dans un fichier JSON du profil utilisateur :
  Windows : %USERPROFILE%\.dictee\config.json
  Linux   : ~/.dictee/config.json
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

PROVIDERS = ("mistral", "openai", "gemini")
LANGUAGES = ("auto", "fa", "fr")
DEFAULT_HOTKEY = "win+alt+h"


def config_path() -> Path:
    override = os.environ.get("DICTEE_CONFIG_DIR")
    base = Path(override) if override else Path.home() / ".dictee"
    return base / "config.json"


@dataclass
class Config:
    provider: str = "mistral"
    api_keys: dict[str, str] = field(default_factory=dict)
    language: str = "auto"
    hotkey: str = DEFAULT_HOTKEY

    def api_key(self) -> str:
        return self.api_keys.get(self.provider, "").strip()

    def validate(self) -> list[str]:
        errors = []
        if self.provider not in PROVIDERS:
            errors.append(f"Fournisseur inconnu : {self.provider}")
        if self.language not in LANGUAGES:
            errors.append(f"Langue inconnue : {self.language}")
        if not self.api_key():
            errors.append(f"Aucune clé API configurée pour {self.provider}")
        return errors


def load_config(path: Path | None = None) -> Config:
    path = path or config_path()
    if not path.exists():
        return Config()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return Config()
    config = Config()
    if data.get("provider") in PROVIDERS:
        config.provider = data["provider"]
    if data.get("language") in LANGUAGES:
        config.language = data["language"]
    if isinstance(data.get("hotkey"), str) and data["hotkey"].strip():
        config.hotkey = data["hotkey"].strip().lower()
    keys = data.get("api_keys")
    if isinstance(keys, dict):
        config.api_keys = {
            name: str(keys.get(name, "")) for name in PROVIDERS
        }
    return config


def save_config(config: Config, path: Path | None = None) -> Path:
    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "provider": config.provider,
        "api_keys": config.api_keys,
        "language": config.language,
        "hotkey": config.hotkey,
    }
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path
