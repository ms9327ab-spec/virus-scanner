import os
import json
from typing import Any, Dict

class AppConfig:
    """Manages application settings and configuration persistence."""
    
    DEFAULT_CONFIG: Dict[str, Any] = {
        "theme": "Dark",
        "scan_threads": 4,
        "auto_save_reports": True,
        "database_path": "database/liteguard.db"
    }
    
    def __init__(self, filename: str = "config.json") -> None:
        self.filename = filename
        self.config_data = self.DEFAULT_CONFIG.copy()
        self.load()

    def load(self) -> None:
        """Loads configuration from JSON file or creates one with defaults if missing."""
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    # Merge with default config to ensure all keys exist
                    for key, val in self.DEFAULT_CONFIG.items():
                        if key not in loaded:
                            loaded[key] = val
                    self.config_data = loaded
            except Exception as e:
                print(f"Error loading configuration: {e}. Using defaults.")
                self.config_data = self.DEFAULT_CONFIG.copy()
        else:
            self.save()

    def save(self) -> None:
        """Saves current configuration to file."""
        try:
            # Ensure folder of filename exists (in case it is placed in subfolder)
            dir_name = os.path.dirname(self.filename)
            if dir_name and not os.path.exists(dir_name):
                os.makedirs(dir_name, exist_ok=True)
                
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, indent=4)
        except Exception as e:
            print(f"Error saving configuration: {e}")

    @property
    def theme(self) -> str:
        return self.config_data.get("theme", "Dark")

    @theme.setter
    def theme(self, value: str) -> None:
        self.config_data["theme"] = value
        self.save()

    @property
    def scan_threads(self) -> int:
        return int(self.config_data.get("scan_threads", 4))

    @scan_threads.setter
    def scan_threads(self, value: int) -> None:
        self.config_data["scan_threads"] = max(1, min(value, 32))
        self.save()

    @property
    def auto_save_reports(self) -> bool:
        return bool(self.config_data.get("auto_save_reports", True))

    @auto_save_reports.setter
    def auto_save_reports(self, value: bool) -> None:
        self.config_data["auto_save_reports"] = value
        self.save()

    @property
    def database_path(self) -> str:
        return self.config_data.get("database_path", "database/liteguard.db")

    @database_path.setter
    def database_path(self, value: str) -> None:
        self.config_data["database_path"] = value
        self.save()

    def get_absolute_db_path(self) -> str:
        """Returns the absolute path of the SQLite database."""
        path = self.database_path
        if not os.path.isabs(path):
            # Make it relative to the root of workspace
            path = os.path.abspath(path)
        return path
