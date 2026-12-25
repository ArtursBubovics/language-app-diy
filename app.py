import streamlit as st

st.title("Language-app") 


cards = [
    {"word": "la manzana", "translation": "яблоко", "phrase": "Quiero comer una manzana."},
    {"word": "el agua", "translation": "вода", "phrase": "Necesito un vaso de agua."},
    {"word": "la casa", "translation": "дом", "phrase": "Mi casa es tu casa."},
]

if "index" not in st.session_state:
    st.session_state["index"] = 0

card = cards[st.session_state["index"]]


if st.button("Следующая ➡️"):
    st.session_state["index"] += 1
    if st.session_state["index"] >= len(cards):
        st.session_state["index"] = 0
        
    st.rerun()
        
st.header(card["word"])

if st.button("Показать перевод"):
    st.write(card["translation"])
    st.write(card["phrase"])