from datetime import date, timedelta

TOP_N = 30       # "bottleneck" window
MAX_GRAD = 10    # max active learning cards inside top 30

OFFSETS = {
    "vocab": {"hard": 30, "norm": 100, "easy": 500},
    "grammar": {"hard": 10, "norm": 30, "easy": 100},
}


def get_offsets(card, kind="vocab"):
    base = OFFSETS.get(kind, OFFSETS["vocab"])
    weight = float(card.get("weight", 1.0))
    return {
        level: max(1, int(round(val * weight)))
        for level, val in base.items()
    }


def _is_due(date_str):
    if not date_str:
        return True
    try:
        return date.fromisoformat(str(date_str)) <= date.today()
    except ValueError:
        return True


def _apply_bottleneck(cards):
    """Keep at most MAX_GRAD learning cards inside the top TOP_N slots."""
    if len(cards) <= TOP_N:
        return cards

    top = cards[:TOP_N]
    rest = cards[TOP_N:]

    kept_top = []
    overflow_learning = []
    learning_count = 0

    for c in top:
        if c.get("status", "learning") == "learning":
            if learning_count < MAX_GRAD:
                kept_top.append(c)
                learning_count += 1
            else:
                overflow_learning.append(c)
        else:
            kept_top.append(c)

    # Pull non-learning cards from rest to fill top back up to TOP_N
    new_rest = []
    for c in rest:
        if len(kept_top) < TOP_N and c.get("status", "learning") != "learning":
            kept_top.append(c)
        else:
            new_rest.append(c)

    return kept_top + overflow_learning + new_rest


def rate_card(cards, level, kind="vocab", target_idx=0):
    if not cards or target_idx < 0 or target_idx >= len(cards):
        return cards

    card = cards.pop(target_idx)
    today = date.today()
    status = card.get("status", "learning")
    weight = float(card.get("weight", 1.0))
    streak = int(card.get("streak", 0))
    star_days = int(card.get("star_days", 5)) or 5
    thaw_progress = int(card.get("thaw_progress", 0))
    pos = get_offsets(card, kind)[level]

    card["reviews"] = int(card.get("reviews", 0)) + 1
    card["last"] = today.isoformat()

    if status == "learned":
        due_now = _is_due(card.get("due_date", ""))
        if due_now:
            if level == "easy":
                weight = min(2.5, round(weight + 0.1, 1))
                star_days = max(star_days + 2, int(round(star_days * max(1.4, round(2.0 * weight, 2)))))
                card["star_days"] = star_days
                card["due_date"] = (today + timedelta(days=star_days)).isoformat()
            elif level == "norm":
                # Light frost: 50% cryo, main interval stays safe!
                card["status"] = "frozen"
                card["thaw_progress"] = 50
                card["star_days"] = star_days
                card["next_thaw_date"] = (today + timedelta(days=1)).isoformat()
            else:  # hard
                # Full cryo: 0%, main interval stays safe!
                weight = max(0.5, round(weight - 0.2, 1))
                card["status"] = "frozen"
                card["thaw_progress"] = 0
                card["star_days"] = star_days
                card["next_thaw_date"] = (today + timedelta(days=1)).isoformat()
        else:
            # Reviewed before due date: keep interval safe, gentle drop to cryo only on hard
            if level == "hard":
                weight = max(0.5, round(weight - 0.1, 1))
                card["status"] = "frozen"
                card["thaw_progress"] = 25
                card["star_days"] = star_days
                card["next_thaw_date"] = (today + timedelta(days=1)).isoformat()

    elif status == "frozen":
        thaw_coeff = float(card.get("thaw_coeff", 1.0))
        thaw_int = int(card.get("thaw_interval", 1)) or 1
        thaw_due = _is_due(card.get("next_thaw_date", ""))

        if thaw_due:
            if level == "easy":
                thaw_progress = min(100, thaw_progress + 25)
                thaw_coeff = min(2.5, round(thaw_coeff + 0.1, 1))
                thaw_int = max(1, int(round(thaw_int * max(1.2, thaw_coeff))))
            elif level == "hard":
                thaw_progress = max(0, thaw_progress - 25)
                thaw_coeff = max(0.5, round(thaw_coeff - 0.2, 1))
                thaw_int = 1

            card["thaw_coeff"] = thaw_coeff
            card["thaw_interval"] = thaw_int

            if thaw_progress >= 100:
                # Fully thawed -> back to Learned with preserved star_days!
                card["status"] = "learned"
                card["thaw_progress"] = 0
                card["thaw_interval"] = 1
                card["next_thaw_date"] = ""
                card["due_date"] = (today + timedelta(days=star_days)).isoformat()
            else:
                card["status"] = "frozen"
                card["thaw_progress"] = thaw_progress
                card["next_thaw_date"] = (today + timedelta(days=thaw_int)).isoformat()

    else:  # learning (0/3 -> 3/3)
        if level == "easy":
            streak = min(3, streak + 1)
            weight = min(2.5, round(weight + 0.1, 1))
        elif level == "hard":
            streak = max(0, streak - 1)
            weight = max(0.5, round(weight - 0.2, 1))

        card["streak"] = streak
        if streak >= 3:
            card["status"] = "learned"
            card["star_days"] = star_days
            card["due_date"] = (today + timedelta(days=star_days)).isoformat()
        else:
            card["status"] = "learning"

    card["weight"] = weight
    cards.insert(pos, card)
    return _apply_bottleneck(cards)