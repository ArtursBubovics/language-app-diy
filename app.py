import streamlit as st
import storage
import engine

st.title("Language-app") 

cards = storage.load_cards()
tab_dash, tab_vocab, tab_gram, tab_stats = st.tabs([
    "🎯 Dashboard", "📘 Vocabulary", "📙 Grammar", "📊 Progress"
])


card = cards[0]

with tab_dash:
    if "show_answer" not in st.session_state:
        st.session_state["show_answer"] = False

    st.header(card["word"])
    st.caption(f"Reviews: {card.get("reviews", 0)} | Streak: {card.get("streak", 0)} 🔥")

    if not st.session_state["show_answer"]:
        if st.button("👁️ Show translation"):
            st.session_state["show_answer"] = True
            st.rerun()
    else:
        st.write(card["translation"])
        st.write(card["phrase"])

    col1, col2, col3 = st.columns(3)
    if col1.button("🔴 Hard"):
        cards = engine.rate_card(cards, "hard")
        storage.save_cards(cards)
        st.session_state["show_answer"] = False
        st.rerun()

    if col2.button("🟡 Normal"):
        cards = engine.rate_card(cards, "norm")
        storage.save_cards(cards)
        st.session_state["show_answer"] = False

        st.rerun()

    if col3.button("🟢 Easy"):
        cards = engine.rate_card(cards, "easy")
        storage.save_cards(cards)
        st.session_state["show_answer"] = False
        st.rerun()


with tab_vocab:
    st.divider()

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
                storage.save_cards(cards)
                st.rerun()
    st.dataframe(cards, use_container_width=True)
with tab_gram:
    pass

with tab_stats:
    pass