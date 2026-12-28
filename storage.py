import json
from pathlib import Path

DATA_FILE = Path(__file__).with_name("data.json")

def load_cards():
    text = DATA_FILE.read_text(encoding="utf-8") # būs vienkārši str
    return json.loads(text) #parveidoju json


def save_cards(cards):
    text = json.dumps(cards, ensure_ascii=False, indent=2) #iepakojam str # indent smukas atstarpes # ensure_ascii
    DATA_FILE.write_text(text, encoding="utf-8")