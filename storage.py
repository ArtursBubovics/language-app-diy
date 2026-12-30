import json
from datetime import date
from pathlib import Path

def _get_path(lang, kind):
    return Path(__file__).parent / "data" / lang / f"{kind}.json"

def load_cards(lang, kind):
    path = _get_path(lang, kind)
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8").strip() # būs vienkārši str
    if not text: # ja fails tukšs citādi json.loads metīs kļūdu
        return []
    return json.loads(text) #parveidoju json


def save_cards(cards, lang, kind):
    path = _get_path(lang, kind)

    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(cards, ensure_ascii=False, indent=2) #iepakojam str # indent smukas atstarpes # ensure_ascii
    path.write_text(text, encoding="utf-8")


def load_daily(lang):
    path = _get_path(lang, "daily")
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return {}
    return json.loads(text)


def log_review(lang):
    daily = load_daily(lang)
    today = date.today().isoformat()
    daily[today] = daily.get(today, 0) + 1
    save_cards(daily, lang, "daily")