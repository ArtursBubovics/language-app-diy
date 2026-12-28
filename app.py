import streamlit as st
import storage

st.title("Language-app") 

cards = storage.load_cards()

if "index" not in st.session_state:
    st.session_state["index"] = 0

card = cards[st.session_state["index"]]


if st.button("Next ➡️"):
    st.session_state["index"] += 1
    if st.session_state["index"] >= len(cards):
        st.session_state["index"] = 0
        
    st.rerun()
        
st.header(card["word"])

if st.button("Show translation"):
    st.write(card["translation"])
    st.write(card["phrase"])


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