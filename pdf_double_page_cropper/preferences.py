from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from .localization import DEFAULT_LANGUAGE, Language, get_language

APP_DIR_NAME = "pdf-double-page-cropper"


@dataclass(slots=True)
class AppPreferences:
    input_path: str = ""
    output_path: str = ""
    page_range: str = ""
    order: str = "lr"
    language: Language = DEFAULT_LANGUAGE
    last_suggested_output: str = ""


def get_preferences_path(path: str | Path | None = None) -> Path:
    if path is not None:
        return Path(path).expanduser().resolve()

    appdata = os.getenv("APPDATA")
    if appdata:
        return Path(appdata) / APP_DIR_NAME / "preferences.json"

    xdg_config_home = os.getenv("XDG_CONFIG_HOME")
    if xdg_config_home:
        return Path(xdg_config_home) / APP_DIR_NAME / "preferences.json"

    return Path.home() / ".config" / APP_DIR_NAME / "preferences.json"


def load_preferences(path: str | Path | None = None) -> AppPreferences:
    preferences_path = get_preferences_path(path)
    if not preferences_path.exists():
        return AppPreferences()

    try:
        raw_data = json.loads(preferences_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppPreferences()

    order = "rl" if raw_data.get("order") == "rl" else "lr"

    return AppPreferences(
        input_path=str(raw_data.get("input_path", "") or ""),
        output_path=str(raw_data.get("output_path", "") or ""),
        page_range=str(raw_data.get("page_range", "") or ""),
        order=order,
        language=get_language(raw_data.get("language")),
        last_suggested_output=str(raw_data.get("last_suggested_output", "") or ""),
    )


def save_preferences(
    preferences: AppPreferences,
    path: str | Path | None = None,
) -> Path:
    preferences_path = get_preferences_path(path)
    preferences_path.parent.mkdir(parents=True, exist_ok=True)
    preferences_path.write_text(
        json.dumps(asdict(preferences), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return preferences_path
