def rate_card(cards, level):
    OFFSETS = {"hard": 2, "norm": 5, "easy": 100}
    pos = OFFSETS[level]
    card = cards.pop(0)
    card["reviews"] = card.get("reviews", 0) + 1

    if level == "easy": 
        card["streak"] = card.get("streak", 0) + 1
    elif level == "hard": 
        card["streak"] = 0

    if card.get("streak", 0) >= 3:
        card["status"] = "learned"
    else: 
        card["status"] = "learning"

    cards.insert(pos, card)
    return cards