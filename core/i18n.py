UI_TEXT = {
    "en": {
        "app_title": "Language App",
        "focus_mode": "🎯 Focus Mode",
        "tabs": ["🎯 Dashboard", "📌 Weekly Stack", "📘 Vocabulary", "📙 Grammar", "📊 Progress"],
        "show_translation": "👁️ Show translation",
        "hard": "🔴 Hard",
        "norm": "🟡 Normal",
        "easy": "🟢 Easy",
        "shortcuts_hint": "⌨️ Space — reveal · 1 / 2 / 3 — Hard / Normal / Easy",
    },
    "ru": {
        "app_title": "Тренажёр языков",
        "focus_mode": "🎯 Чистый режим",
        "tabs": ["🎯 Дашборд", "📌 Стек недели", "📘 Словарь", "📙 Грамматика", "📊 Прогресс"],
        "show_translation": "👁️ Показать перевод",
        "hard": "🔴 Сложно",
        "norm": "🟡 Норм",
        "easy": "🟢 Легко",
        "shortcuts_hint": "⌨️ Пробел — ответ · 1 / 2 / 3 — Сложно / Норм / Легко",
    },
    "lv": {
        "app_title": "Valodu trenažieris",
        "focus_mode": "🎯 Fokusa režīms",
        "tabs": ["🎯 Panelis", "📌 Nedēļas steks", "📘 Vārdnīca", "📙 Gramatika", "📊 Progress"],
        "show_translation": "👁️ Parādīt tulkojumu",
        "hard": "🔴 Grūti",
        "norm": "🟡 Normāli",
        "easy": "🟢 Viegli",
        "shortcuts_hint": "⌨️ Space — atbilde · 1 / 2 / 3 — Grūti / Normāli / Viegli",
    },
}


def t(ui_lang, key):
    """Atgriež lokalizēto saskarnes tekstu dotajai valodai un atslēgai."""
    return UI_TEXT.get(ui_lang, UI_TEXT["en"]).get(key, key)
