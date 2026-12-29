"""Source strings are English. Translations live in locale/<language>.json."""
import json
from pathlib import Path

LANGUAGES = {"nl": "Nederlands", "en": "English"}


class Language:
    def __init__(self, code="nl"):
        self.set(code)

    def set(self, code):
        self.code = code if code in LANGUAGES else "nl"
        path = Path(__file__).parent / "locale" / f"{self.code}.json"
        self.texts = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def __call__(self, text, *values):
        return self.texts.get(text, text).format(*values)
