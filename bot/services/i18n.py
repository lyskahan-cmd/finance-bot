"""Load localized strings from the project's locale JSON files."""
import json
from functools import lru_cache
from pathlib import Path

LOCALE_DIRECTORY = Path(__file__).resolve().parents[2] / "locales"

@lru_cache(maxsize=2)
def _load_locale(language: str) -> dict:
    if language not in {"ru", "en"}:
        language = "ru"
    with (LOCALE_DIRECTORY / f"{language}.json").open(encoding="utf-8") as locale_file:
        return json.load(locale_file)

def text(language: str, key: str, **values: str) -> str:
    """Return a dotted-key translation, such as onboarding.rate_prompt."""
    value: object = _load_locale(language)
    for part in key.split("."):
        if not isinstance(value, dict) or part not in value:
            raise KeyError(f"Missing locale key {language}.{key}")
        value = value[part]
    if not isinstance(value, str):
        raise TypeError(f"Locale key {language}.{key} is not text")
    return value.format(**values)
