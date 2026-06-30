from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class AppPaths:
    root: Path
    config_dir: Path
    settings_file: Path
    logs_dir: Path

    @classmethod
    def create_default(cls) -> "AppPaths":
        root = Path(__file__).resolve().parent.parent
        appdata_root = Path(os.environ.get("APPDATA", str(Path.home()))) / "AirType"
        config_dir = appdata_root / "config"
        settings_file = config_dir / "settings.json"
        logs_dir = appdata_root / "logs"
        config_dir.mkdir(parents=True, exist_ok=True)
        logs_dir.mkdir(parents=True, exist_ok=True)
        return cls(root=root, config_dir=config_dir, settings_file=settings_file, logs_dir=logs_dir)


@dataclass(slots=True)
class AppSettings:
    credentials_file: str = ""
    microphone_name: str = ""
    language_code: str = "en-US"
    startup_with_windows: bool = False
    enable_floating_icon: bool = True
    sample_rate: int = 16000
    recording_channels: int = 1
    focus_poll_interval_ms: int = 75
    logs_dir: str = ""
    preferred_input_device_index: int | None = None
    use_streaming_recognition: bool = True
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, payload: dict[str, Any]) -> "AppSettings":
        known_keys = {field.name for field in cls.__dataclass_fields__.values()}
        known_values = {key: payload.get(key) for key in known_keys if key in payload}
        extras = {key: value for key, value in payload.items() if key not in known_keys and key != "hotkey"}
        settings = cls(**known_values)
        settings.extra = extras
        return settings

    def to_mapping(self) -> dict[str, Any]:
        payload = asdict(self)
        payload.update(self.extra)
        payload.pop("extra", None)
        return payload


def update_windows_startup(enabled: bool) -> None:
    import sys
    try:
        import winreg
    except ImportError:
        return

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_name = "AirType"
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
    except OSError:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)

    if enabled:
        if getattr(sys, "frozen", False):
            cmd = f'"{sys.executable}"'
        else:
            main_py = Path(__file__).resolve().parent.parent / "main.py"
            cmd = f'"{sys.executable}" "{main_py}"'
        winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
    else:
        try:
            winreg.DeleteValue(key, app_name)
        except OSError:
            pass
    winreg.CloseKey(key)


class SettingsManager:
    def __init__(self, paths: AppPaths) -> None:
        self.paths = paths

    def load(self) -> AppSettings:
        if not self.paths.settings_file.exists():
            settings = self._load_template()
        else:
            with self.paths.settings_file.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
            settings = AppSettings.from_mapping(data)
        if not settings.logs_dir:
            settings.logs_dir = str(self.paths.logs_dir)
        
        try:
            update_windows_startup(settings.startup_with_windows)
        except Exception:
            pass
        return settings

    def save(self, settings: AppSettings) -> None:
        self.paths.config_dir.mkdir(parents=True, exist_ok=True)
        with self.paths.settings_file.open("w", encoding="utf-8") as handle:
            json.dump(settings.to_mapping(), handle, indent=2, ensure_ascii=True)
        
        try:
            update_windows_startup(settings.startup_with_windows)
        except Exception:
            pass

    def _load_template(self) -> AppSettings:
        template_path = self.paths.root / "config" / "settings.json"
        if template_path.exists():
            with template_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
            settings = AppSettings.from_mapping(data)
            if not settings.logs_dir:
                settings.logs_dir = str(self.paths.logs_dir)
            return settings
        return AppSettings(logs_dir=str(self.paths.logs_dir))

