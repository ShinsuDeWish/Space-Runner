import json
from pathlib import Path

SETTINGS_FILE = Path(__file__).resolve().parent.parent / "settings.json"

DEFAULTS = {
    "screen_shake": True,
    "particles": True,
    "show_fps": False,
    "fullscreen": False,
}


class Settings:
    """Options du jeu, sauvegardées dans settings.json."""

    def __init__(self):
        self.values = dict(DEFAULTS)
        self.load()

    def load(self):
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return

        if isinstance(data, dict):
            for key in DEFAULTS:
                if isinstance(data.get(key), bool):
                    self.values[key] = data[key]

    def save(self):
        try:
            SETTINGS_FILE.write_text(
                json.dumps(self.values, indent=4), encoding="utf-8"
            )
        except OSError:
            pass

    def __getitem__(self, key):
        return self.values[key]

    def toggle(self, key):
        self.values[key] = not self.values[key]
        self.save()
