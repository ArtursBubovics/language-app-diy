import json
from datetime import date
from pathlib import Path


def _get_path(lang, kind):
    """Izveido ceļu uz failu data/{lang}/{kind}.json."""
    return Path(__file__).parent.parent / "data" / lang / f"{kind}.json"


def load_cards(lang, kind):
    """Ielādē kartīšu sarakstu no JSON faila; ja fails neeksistē vai ir bojāts, atgriež []."""
    path = _get_path(lang, kind)
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            return []
        data = json.loads(text)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_cards(cards, lang, kind):
    """Saglabā kartītes vai statistiku JSON failā ar UTF-8 kodējumu."""
    path = _get_path(lang, kind)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(cards, ensure_ascii=False, indent=2)
        path.write_text(text, encoding="utf-8")
    except OSError:
        pass


def load_daily(lang):
    """Ielādē dienas atkārtojumu skaitītājus {YYYY-MM-DD: skaits}."""
    path = _get_path(lang, "daily")
    if not path.exists():
        return {}
    try:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            return {}
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def log_review(lang):
    """Palielina šodienas atkārtojumu skaitu izvēlētajai valodai."""
    daily = load_daily(lang)
    today = date.today().isoformat()
    daily[today] = daily.get(today, 0) + 1
    save_cards(daily, lang, "daily")
