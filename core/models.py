from datetime import date, timedelta

OFFSETS = {
    "vocab": {"hard": 30, "norm": 100, "easy": 500},
    "vocab_rev": {"hard": 30, "norm": 100, "easy": 500},
    "grammar": {"hard": 10, "norm": 30, "easy": 100},
}

THAW_DAYS = {0: 1, 25: 2, 50: 3, 75: 5}


def _safe_int(val, default=0):
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _safe_float(val, default=1.0):
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def make_vocab_card(word, translation, pron="", phrase="", phrase_tr="", extra=""):
    """Izveido jaunu vārdu kartīti ar noklusējuma SRS laukiem."""
    return {
        "word": str(word or "").strip(),
        "translation": str(translation or "").strip(),
        "pron": str(pron or "").strip(),
        "phrase": str(phrase or "").strip(),
        "phrase_tr": str(phrase_tr or "").strip(),
        "extra": str(extra or "").strip(),
        "reviews": 0,
        "streak": 0,
        "status": "learning",
        "weight": 1.0,
    }


def make_grammar_card(rule, cheat, phrase="", phrase_tr="", extra=""):
    """Izveido jaunu gramatikas kartīti ar noklusējuma SRS laukiem."""
    return {
        "rule": str(rule or "").strip(),
        "cheat": str(cheat or "").strip(),
        "phrase": str(phrase or "").strip(),
        "phrase_tr": str(phrase_tr or "").strip(),
        "extra": str(extra or "").strip(),
        "reviews": 0,
        "streak": 0,
        "status": "learning",
        "weight": 1.0,
    }


def clean_cards(rows, kind="vocab"):
    """Iztīra st.data_editor rindas, noņemot tukšus ierakstus un None vērtības."""
    cleaned = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if kind == "stack":
            phrase = str(row.get("phrase") or "").strip()
            if not phrase:
                continue
            cleaned.append({
                "phrase": phrase,
                "note": str(row.get("note") or "").strip(),
                "pron": str(row.get("pron") or "").strip(),
                "example": str(row.get("example") or "").strip(),
                "status": "stack",
            })
        elif kind == "grammar":
            rule = str(row.get("rule") or "").strip()
            if not rule:
                continue
            item = Card(row).to_dict()
            item["rule"] = rule
            item["cheat"] = str(row.get("cheat") or "").strip()
            item["phrase"] = str(row.get("phrase") or "").strip()
            item["phrase_tr"] = str(row.get("phrase_tr") or "").strip()
            item["extra"] = str(row.get("extra") or "").strip()
            cleaned.append(item)
        else:
            word = str(row.get("word") or "").strip()
            if not word:
                continue
            item = Card(row).to_dict()
            item["word"] = word
            item["translation"] = str(row.get("translation") or "").strip()
            item["pron"] = str(row.get("pron") or "").strip()
            item["phrase"] = str(row.get("phrase") or "").strip()
            item["phrase_tr"] = str(row.get("phrase_tr") or "").strip()
            item["extra"] = str(row.get("extra") or "").strip()
            cleaned.append(item)
    return cleaned


def is_date_due(date_str):
    """Atgriež True, ja ISO datums ir tukšs, nederīgs vai jau pienācis."""
    if not date_str:
        return True
    try:
        return date.fromisoformat(str(date_str)) <= date.today()
    except ValueError:
        return True


def calc_thaw_days(progress, coeff=1.0):
    """Aprēķina dienu skaitu līdz nākamajam Cryo atkausēšanas solim."""
    base = THAW_DAYS.get(int(progress), 1)
    coeff = max(0.5, min(2.0, float(coeff)))
    return max(1, int(round(base * coeff)))


class Card:
    """Viena mācību kartīte ar atkārtošanas (Learning / Learned / Cryo) loģiku."""

    def __init__(self, data):
        self.data = dict(data)
        self.status = str(self.data.get("status") or "learning")
        self.weight = _safe_float(self.data.get("weight"), 1.0)
        self.streak = _safe_int(self.data.get("streak"), 0)
        self.reviews = _safe_int(self.data.get("reviews"), 0)
        self.star_days = _safe_int(self.data.get("star_days"), 5) or 5
        self.due_date = str(self.data.get("due_date") or "")
        self.thaw_progress = _safe_int(self.data.get("thaw_progress"), 0)
        self.thaw_coeff = _safe_float(self.data.get("thaw_coeff"), 1.0)
        self.thaw_interval = _safe_int(self.data.get("thaw_interval"), 1) or 1
        self.next_thaw_date = str(self.data.get("next_thaw_date") or "")
        self.last = str(self.data.get("last") or "")

    def is_due(self):
        """Atgriež True, ja iemācītā vai sasaldētā kartīte jāatkārto šodien."""
        if self.status == "learned":
            return is_date_due(self.due_date)
        if self.status == "frozen":
            return is_date_due(self.next_thaw_date)
        return False

    def get_offsets(self, kind="vocab"):
        """Aprēķina rindas nobīdes (Hard / Normal / Easy) atkarībā no kartītes svara."""
        base = OFFSETS.get(kind, OFFSETS["vocab"])
        result = {}
        for level, val in base.items():
            result[level] = max(1, int(round(val * self.weight)))
        return result

    def rate(self, level, kind="vocab"):
        """Atjaunina kartītes statusu un intervālus pēc novērtējuma; atgriež (nobīde, paziņojums)."""
        today = date.today()
        pos = self.get_offsets(kind)[level]
        self.reviews += 1
        self.last = today.isoformat()
        msg = ""

        if self.status == "learned":
            if is_date_due(self.due_date):
                if level == "easy":
                    self.weight = min(2.5, round(self.weight + 0.1, 1))
                    mult = max(1.4, round(2.0 * self.weight, 2))
                    self.star_days = max(self.star_days + 2, int(round(self.star_days * mult)))
                    self.due_date = (today + timedelta(days=self.star_days)).isoformat()
                    msg = f"🔵 Learned! Interval → {self.star_days}d (⚡ x{self.weight:.1f})"
                elif level == "norm":
                    self.status = "frozen"
                    self.thaw_progress = 50
                    self.thaw_coeff = 1.0
                    self.thaw_interval = calc_thaw_days(50, 1.0)
                    self.next_thaw_date = (today + timedelta(days=self.thaw_interval)).isoformat()
                    msg = f"❄️ Cryo 50% · 🏆 Safe: {self.star_days}d"
                else:
                    self.status = "frozen"
                    self.thaw_progress = 0
                    self.thaw_coeff = 1.0
                    self.thaw_interval = calc_thaw_days(0, 1.0)
                    self.next_thaw_date = (today + timedelta(days=self.thaw_interval)).isoformat()
                    msg = f"🧊 Cryo 0% · 🏆 Safe: {self.star_days}d"
            else:
                msg = f"🔵 Safe review · due {self.due_date}"

        elif self.status == "frozen":
            if is_date_due(self.next_thaw_date):
                if level == "easy":
                    self.thaw_progress = min(100, self.thaw_progress + 25)
                    self.thaw_coeff = min(2.0, round(self.thaw_coeff + 0.1, 1))
                elif level == "hard":
                    self.thaw_progress = max(0, self.thaw_progress - 25)
                    self.thaw_coeff = max(0.5, round(self.thaw_coeff - 0.1, 1))

                if self.thaw_progress >= 100:
                    self.status = "learned"
                    self.thaw_progress = 0
                    self.thaw_coeff = 1.0
                    self.thaw_interval = 1
                    self.next_thaw_date = ""
                    self.due_date = (today + timedelta(days=self.star_days)).isoformat()
                    msg = f"🔥 Fully thawed! Back to 🔵 Learned ({self.star_days}d)"
                else:
                    self.thaw_interval = calc_thaw_days(self.thaw_progress, self.thaw_coeff)
                    self.next_thaw_date = (today + timedelta(days=self.thaw_interval)).isoformat()
                    msg = f"🌡️ Thawing: {self.thaw_progress}% · next in {self.thaw_interval}d"
            else:
                msg = f"⏸️ Cryo paused until {self.next_thaw_date}"

        else:
            if level == "easy":
                self.streak = min(3, self.streak + 1)
            elif level == "hard":
                self.streak = max(0, self.streak - 1)

            if self.streak >= 3:
                self.status = "learned"
                self.streak = 0
                self.star_days = max(5, int(round(5 * self.weight)))
                self.due_date = (today + timedelta(days=self.star_days)).isoformat()
                msg = f"🎉 Graduated to 🔵 Learned! ({self.star_days}d)"
            else:
                self.status = "learning"
                msg = f"🟡 Learning ({self.streak}/3)"

        return pos, msg

    def to_dict(self):
        """Pārvērš kartītes stāvokli atpakaļ vārdnīcā saglabāšanai JSON."""
        out = dict(self.data)
        out["status"] = self.status
        out["weight"] = self.weight
        out["streak"] = self.streak
        out["reviews"] = self.reviews
        out["star_days"] = self.star_days
        out["due_date"] = self.due_date
        out["thaw_progress"] = self.thaw_progress
        out["thaw_coeff"] = self.thaw_coeff
        out["thaw_interval"] = self.thaw_interval
        out["next_thaw_date"] = self.next_thaw_date
        out["last"] = self.last
        return out


class Deck:
    """Kartīšu kava (Card objektu kopums) ar statistikas un kārtošanas metodēm."""

    def __init__(self, raw_cards, kind="vocab"):
        self.kind = kind
        self.cards = [Card(c) for c in raw_cards]

    def stats(self):
        """Saskaita kartītes pa statusiem un kopējo atkārtojumu skaitu."""
        total = len(self.cards)
        learned = sum(1 for c in self.cards if c.status == "learned")
        frozen = sum(1 for c in self.cards if c.status == "frozen")
        reviews = sum(c.reviews for c in self.cards)
        learning = total - learned - frozen
        return {
            "total": total,
            "learning": learning,
            "frozen": frozen,
            "learned": learned,
            "reviews": reviews,
        }

    def prioritize_due(self):
        """Pārvieto šodien atkārtojamās Learned un Cryo kartītes rindas sākumā."""
        due = [c for c in self.cards if c.is_due()]
        other = [c for c in self.cards if not c.is_due()]
        self.cards = due + other
        return self

    def to_list(self):
        """Pārvērš visus Card objektus atpakaļ vārdnīcu sarakstā."""
        return [c.to_dict() for c in self.cards]
