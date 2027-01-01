from pathlib import Path
import streamlit as st
from core import engine, i18n, storage
from ui import study_view, tabs_view

st.set_page_config(page_title="Language App", page_icon="🎯", layout="wide")

css_file = Path(__file__).parent / "ui" / "styles.css"
if css_file.exists():
    st.markdown(f"<style>{css_file.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

LANGUAGES = {
    "es": "🇪🇸 Spanish",
    "en": "🇬🇧 English",
    "lv": "🇱🇻 Latvian",
}
SPEECH_CODES = {
    "es": "es-ES",
    "en": "en-GB",
    "lv": "lv-LV",
}

with st.sidebar:
    ui_lang = st.selectbox(
        "🌐 Language",
        options=["en", "ru", "lv"],
        format_func=lambda c: {"en": "🇬🇧 English", "ru": "🇷🇺 Русский", "lv": "🇱🇻 Latviešu"}[c],
        key="ui_lang",
    )

hdr_l, hdr_r = st.columns([6, 1.5], vertical_alignment="center")
with hdr_l:
    lang = st.pills(
        "Language",
        options=list(LANGUAGES.keys()),
        format_func=lambda code: LANGUAGES[code],
        default="es",
        label_visibility="collapsed",
    ) or "es"
with hdr_r:
    focus_mode = st.toggle(i18n.t(ui_lang, "focus_mode"), value=False)

if not focus_mode:
    st.title(i18n.t(ui_lang, "app_title"))

cards = engine.prioritize_due(storage.load_cards(lang, "vocab"))
raw_rev = storage.load_cards(lang, "vocab_rev")
cards_rev = engine.prioritize_due(engine.sync_reverse_deck(cards, raw_rev))
if cards_rev != raw_rev:
    storage.save_cards(cards_rev, lang, "vocab_rev")

grammar = engine.prioritize_due(storage.load_cards(lang, "grammar"))
stack = storage.load_cards(lang, "stack")
speech_code = SPEECH_CODES.get(lang, "es-ES")

if st.session_state.get("_toast"):
    st.toast(st.session_state.pop("_toast"))

if focus_mode:
    study_view.render_weekly_stack_section(cards, stack, lang, speech_code)
    study_view.render_study_section(cards, cards_rev, grammar, lang, ui_lang, speech_code)
    st.stop()

tab_dash, tab_stack, tab_vocab, tab_gram, tab_stats = st.tabs(i18n.t(ui_lang, "tabs"))

with tab_dash:
    study_view.render_weekly_stack_section(cards, stack, lang, speech_code)
    study_view.render_study_section(cards, cards_rev, grammar, lang, ui_lang, speech_code)

with tab_stack:
    tabs_view.render_stack_tab(cards, stack, lang)

with tab_vocab:
    tabs_view.render_vocab_tab(cards, lang)

with tab_gram:
    tabs_view.render_grammar_tab(grammar, lang)

with tab_stats:
    tabs_view.render_progress_tab(cards, cards_rev, grammar, stack, lang)
