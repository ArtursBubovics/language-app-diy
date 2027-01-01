from core.models import Card, Deck, make_vocab_card

TOP_N = 30
MAX_LEARNING_TOP = 10
VOCAB_FIELDS = ("word", "translation", "pron", "phrase", "phrase_tr", "extra")


def get_offsets(card_dict, kind="vocab"):
    """Atgriež Hard/Normal/Easy rindas nobīdes dotajai kartītei."""
    return Card(card_dict).get_offsets(kind)


def is_card_due(card_dict):
    """Pārbauda, vai kartīte ir jāatkārto šodien."""
    return Card(card_dict).is_due()


def prioritize_due(cards):
    """Novieto šodien atkārtojamās kartītes rindas sākumā."""
    return Deck(cards).prioritize_due().to_list()


def sync_reverse_deck(vocab, vocab_rev):
    """Sinhronizē apgriezto kavu (Tulkojums -> Vārds) ar pamatvārdnīcu."""
    vocab_map = {}
    for c in vocab:
        word = str(c.get("word", "")).strip()
        tr = str(c.get("translation", "")).strip()
        if word and tr:
            vocab_map[word.lower()] = c

    synced = []
    seen = set()

    for rc in vocab_rev:
        key = str(rc.get("word", "")).strip().lower()
        if key in vocab_map and key not in seen:
            src = vocab_map[key]
            item = dict(rc)
            for f in VOCAB_FIELDS:
                item[f] = src.get(f, "")
            synced.append(item)
            seen.add(key)

    for key, src in vocab_map.items():
        if key not in seen:
            synced.append(make_vocab_card(
                src["word"],
                src["translation"],
                src.get("pron", ""),
                src.get("phrase", ""),
                src.get("phrase_tr", ""),
                src.get("extra", ""),
            ))
            seen.add(key)

    return synced


def apply_bottleneck(cards):
    """Ierobežo aktīvo Learning kartīšu skaitu pirmajās TOP_N pozīcijās līdz MAX_LEARNING_TOP."""
    if len(cards) <= TOP_N:
        return cards

    top = cards[:TOP_N]
    rest = cards[TOP_N:]

    kept_top = []
    extra_learning = []
    learning_count = 0

    for c in top:
        if c.get("status", "learning") == "learning":
            if learning_count < MAX_LEARNING_TOP:
                kept_top.append(c)
                learning_count += 1
            else:
                extra_learning.append(c)
        else:
            kept_top.append(c)

    new_rest = []
    for c in rest:
        if len(kept_top) < TOP_N and c.get("status", "learning") != "learning":
            kept_top.append(c)
        else:
            new_rest.append(c)

    return kept_top + extra_learning + new_rest


def rate_card(cards, level, kind="vocab", target_idx=0):
    """Novērtē kartīti, ievieto to atpakaļ rindā un piemēro ierobežojumu + prioritāti."""
    if not cards or target_idx < 0 or target_idx >= len(cards):
        return cards, ""

    card = Card(cards.pop(target_idx))
    pos, msg = card.rate(level, kind)
    cards.insert(min(len(cards), target_idx + pos), card.to_dict())

    cards = apply_bottleneck(cards)
    cards = prioritize_due(cards)
    return cards, msg
