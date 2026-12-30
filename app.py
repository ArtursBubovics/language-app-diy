import html
from pathlib import Path
import streamlit as st
import storage
import engine

st.set_page_config(page_title="Language App", page_icon="🎯", layout="wide")

st.title("Language-app")

css_file = Path(__file__).with_name("styles.css")
if css_file.exists():
    st.markdown(f"<style>{css_file.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

LANGUAGES = {
    "es": "Spanish",
    "en": "English",
    "lv": "Latvian",
}

lang = st.pills(
    "Language",
    options=list(LANGUAGES.keys()),
    format_func=lambda code: LANGUAGES[code],
    default="es",
    label_visibility="collapsed",
)
if not lang:
    lang = "es"

cards = storage.load_cards(lang, "vocab")
grammar = storage.load_cards(lang, "grammar")
stack = storage.load_cards(lang, "stack")

tab_dash, tab_vocab, tab_gram, tab_stats = st.tabs([
    "🎯 Dashboard", "📘 Vocabulary", "📙 Grammar", "📊 Progress"
])

with tab_dash:
    if stack:
        st.markdown(
            f'<div class="zf-hdr"><span>📌 WEEKLY STACK</span><small>{len(stack)} phrases</small></div>',
            unsafe_allow_html=True,
        )
        cards_html = "".join(
            f'<div class="zf-stack-card">'
            f'<div class="zf-stack-phrase">{html.escape(item["phrase"])}</div>'
            f'<div class="zf-stack-note">{html.escape(item.get("note", ""))}</div>'
            f'</div>'
            for item in stack
        )
        st.markdown(f'<div class="zf-stack-grid">{cards_html}</div>', unsafe_allow_html=True)

    with st.container(border=True):
        mode = st.radio("Mode", ["📘 Words", "📙 Grammar"], horizontal=True)

        if mode == "📘 Words":
            deck = cards
            kind = "vocab"
        else:
            deck = grammar
            kind = "grammar"

        if not deck:
            st.info("No cards yet for this language. Add your first one in the Vocabulary / Grammar tab!")
        else:
            card = deck[0]

            if mode == "📘 Words":
                direction = st.radio(
                    "Direction",
                    ["Front: Word → Translation", "Back: Translation → Word"],
                    horizontal=True,
                )

                if direction.startswith("Front"):
                    question = card["word"]
                    answer = card["translation"]
                else:
                    question = card["translation"]
                    answer = card["word"]
            else:
                question = card["rule"]
                answer = card["cheat"]

            if "show_answer" not in st.session_state:
                st.session_state["show_answer"] = False

            st.header(question)
            badge = "🔵 Learned" if card.get("status") == "learned" else "🟡 Learning"
            st.caption(f"{badge} | Reviews: {card.get('reviews', 0)} | Streak: {card.get('streak', 0)} 🔥")

            if not st.session_state["show_answer"]:
                if st.button("👁️ Show translation"):
                    st.session_state["show_answer"] = True
                    st.rerun()
            else:
                st.success(answer)
                if card.get("phrase"):
                    st.write(card["phrase"])

            col1, col2, col3 = st.columns(3)
            if col1.button("🔴 Hard", use_container_width=True):
                deck = engine.rate_card(deck, "hard")
                storage.save_cards(deck, lang, kind)
                st.session_state["show_answer"] = False
                st.rerun()

            if col2.button("🟡 Normal", use_container_width=True):
                deck = engine.rate_card(deck, "norm")
                storage.save_cards(deck, lang, kind)
                st.session_state["show_answer"] = False
                st.rerun()

            if col3.button("🟢 Easy", use_container_width=True):
                deck = engine.rate_card(deck, "easy")
                storage.save_cards(deck, lang, kind)
                st.session_state["show_answer"] = False
                st.rerun()


with tab_vocab:
    st.divider()

    with st.expander(f"📌 Weekly Stack ({len(stack)})"):
        if stack:
            for i, item in enumerate(stack):
                sc1, sc2, sc3 = st.columns([6, 1.5, 1])
                sc1.markdown(f"**{item['phrase']}** — {item.get('note', '')}")
                if sc2.button("🎓 To vocab", key=f"stack_move_{lang}_{i}", use_container_width=True):
                    cards.append({
                        "word": item["phrase"],
                        "translation": item.get("note", ""),
                        "phrase": "",
                    })
                    stack.pop(i)
                    storage.save_cards(cards, lang, "vocab")
                    storage.save_cards(stack, lang, "stack")
                    st.rerun()
                if sc3.button("🗑️", key=f"stack_del_{lang}_{i}", use_container_width=True):
                    stack.pop(i)
                    storage.save_cards(stack, lang, "stack")
                    st.rerun()
        else:
            st.caption("Weekly stack is empty.")

        s1, s2 = st.columns(2)
        s_phrase = s1.text_input("Phrase", key=f"stack_phrase_{lang}")
        s_note = s2.text_input("Translation / Note", key=f"stack_note_{lang}")
        if st.button("➕ Add to stack"):
            if s_phrase:
                stack.append({"phrase": s_phrase, "note": s_note})
                storage.save_cards(stack, lang, "stack")
                st.rerun()

    with st.expander("➕ Add card"):
        new_word = st.text_input("Word")
        new_tr = st.text_input("Translation")
        new_phrase = st.text_input("Phrase")
        

        if st.button("💾 Save"):
            if new_word and new_tr:
                new_card = {
                    "word": new_word,
                    "translation": new_tr,
                    "phrase": new_phrase,
                }
                cards.append(new_card)
                storage.save_cards(cards, lang, "vocab")
                st.rerun()
    
    q = st.text_input("🔎 Search", placeholder="Type word or translation...")
    if q:
        shown = [
            c for c in cards
            if q.lower() in c["word"].lower() or q.lower() in c["translation"].lower()
        ]
    else:
        shown = cards
    
    st.dataframe(shown, use_container_width=True)
    with st.expander("✏️ Edit / Delete"):
        edited = st.data_editor(cards, num_rows="dynamic", use_container_width=True)
        if st.button("💾 Save changes"):
            storage.save_cards(edited, lang, "vocab")
            st.rerun()

with tab_gram:
    with st.expander("➕ Add rule"):
        g_rule = st.text_input("Rule")
        g_cheat = st.text_input("Cheat sheet")
        g_phrase = st.text_input("Example")

        if st.button("💾 Save rule"):
            if g_rule and g_cheat:
                new_rule = {"rule": g_rule, "cheat": g_cheat, "phrase": g_phrase}
                grammar.append(new_rule)
                storage.save_cards(grammar, lang, "grammar")
                st.rerun()

    if grammar:
        st.dataframe(grammar, use_container_width=True)
    else:
        st.info("No grammar rules yet. Add your first rule above!")
with tab_stats:
    total = len(cards)
    learned = sum(1 for c in cards if c.get("status") == "learned")
    reviews = sum(c.get("reviews", 0) for c in cards)

    m1, m2, m3 = st.columns(3)
    m1.metric("📚 Total cards", total)
    m2.metric("🔵 Learned", learned)
    m3.metric("🔁 Total reviews", reviews)

    if total > 0:
        pct = int(round((learned / total) * 100))
        st.progress(learned / total, text=f"{pct}% learned")