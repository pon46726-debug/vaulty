import os
import json
from pathlib import Path

CONFIG_DIR = Path.home() / ".vaulty"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "server_url": "http://localhost:8000",
    "access_token": None,
    "refresh_token": None,
    "current_project": None,
}


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r") as f:
            config = json.load(f)
        # merge with defaults for any missing keys
        merged = DEFAULT_CONFIG.copy()
        merged.update(config)
        return merged
    except (json.JSONDecodeError, IOError):
        return DEFAULT_CONFIG.copy()


def save_config(config: dict):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def clear_config():
    if CONFIG_FILE.exists():
        CONFIG_FILE.unlink()