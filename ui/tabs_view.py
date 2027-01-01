from datetime import date, timedelta
import streamlit as st
from core import storage
from core.models import Deck, clean_cards, make_grammar_card, make_vocab_card
from ui.study_view import graduate_stack_items


def render_stack_tab(cards, stack, lang):
    """Parāda Nedēļas steka cilni (pārcelšana, pievienošana, tabulas rediģēšana)."""
    action = st.segmented_control(
        "Stack action",
        ["📋 View & Graduate", "➕ Add phrase", "✏️ Edit table"],
        default="📋 View & Graduate",
        key=f"stack_act_{lang}",
        label_visibility="collapsed",
    ) or "📋 View & Graduate"

    if action == "📋 View & Graduate":
        st.caption("Select phrases to promote from Weekly Stack into Vocabulary as 🟡 Learning.")
        if stack:
            selected = []
            for i, item in enumerate(stack):
                label = f"**{item['phrase']}** — {item.get('note', '')}"
                if st.checkbox(label, key=f"tab_stack_chk_{lang}_{i}"):
                    selected.append(i)

            b1, b2 = st.columns(2)
            if b1.button(f"🎓 Graduate selected ({len(selected)})", disabled=not selected, key=f"tab_stack_grad_{lang}", use_container_width=True):
                graduate_stack_items(cards, stack, selected, lang)
                st.rerun()
            if b2.button(f"🗑️ Delete selected ({len(selected)})", disabled=not selected, key=f"tab_stack_del_{lang}", use_container_width=True):
                new_stack = [item for i, item in enumerate(stack) if i not in selected]
                storage.save_cards(new_stack, lang, "stack")
                st.rerun()
        else:
            st.info("Stack is empty.")

    elif action == "➕ Add phrase":
        c1, c2 = st.columns(2)
        phrase = c1.text_input("Phrase", key=f"tab_stack_phrase_{lang}")
        note = c2.text_input("Translation / Note", key=f"tab_stack_note_{lang}")
        c3, c4 = st.columns(2)
        pron = c3.text_input("Pronunciation (optional)", key=f"tab_stack_pron_{lang}")
        ex = c4.text_input("Example sentence (optional)", key=f"tab_stack_ex_{lang}")
        if st.button("➕ Add phrase", key=f"tab_stack_add_{lang}"):
            if phrase:
                stack.append({"phrase": phrase, "note": note, "pron": pron, "example": ex, "status": "stack"})
                storage.save_cards(stack, lang, "stack")
                st.rerun()

    else:
        if stack:
            edited = st.data_editor(stack, num_rows="dynamic", use_container_width=True, key=f"tab_stack_ed_{lang}")
            if st.button("💾 Save Weekly Stack", key=f"tab_stack_save_{lang}"):
                storage.save_cards(clean_cards(edited, "stack"), lang, "stack")
                st.rerun()
        else:
            st.info("Nothing to edit yet.")


def render_vocab_tab(cards, lang):
    """Parāda Vārdnīcas cilni (meklēšana, pievienošana, rediģēšana)."""
    action = st.segmented_control(
        "Vocab action",
        ["📋 Browse & Search", "➕ Add card", "✏️ Edit / Delete"],
        default="📋 Browse & Search",
        key=f"vocab_act_{lang}",
        label_visibility="collapsed",
    ) or "📋 Browse & Search"

    if action == "📋 Browse & Search":
        q = st.text_input("🔎 Search", placeholder="Type word or translation...", key=f"vocab_q_{lang}")
        shown = []
        for c in cards:
            w = str(c.get("word") or "").lower()
            t = str(c.get("translation") or "").lower()
            if not q or q.lower() in w or q.lower() in t:
                shown.append(c)
        if shown:
            st.dataframe(shown, use_container_width=True)
        else:
            st.info("No vocabulary cards found.")

    elif action == "➕ Add card":
        v1, v2 = st.columns(2)
        word = v1.text_input("Word", key=f"v_word_{lang}")
        tr = v2.text_input("Translation", key=f"v_tr_{lang}")
        v3, v4 = st.columns(2)
        pron = v3.text_input("Pronunciation (optional)", key=f"v_pron_{lang}")
        phrase = v4.text_input("Phrase (optional)", key=f"v_phr_{lang}")
        v5, v6 = st.columns(2)
        phrase_tr = v5.text_input("Phrase translation (optional)", key=f"v_phrtr_{lang}")
        extra = v6.text_input("Extra note (optional)", key=f"v_extra_{lang}")

        if st.button("💾 Save", key=f"v_save_{lang}"):
            if word.strip() and tr.strip():
                cards.append(make_vocab_card(word, tr, pron, phrase, phrase_tr, extra))
                storage.save_cards(cards, lang, "vocab")
                st.rerun()

    else:
        if cards:
            edited = st.data_editor(cards, num_rows="dynamic", use_container_width=True, key=f"v_ed_{lang}")
            if st.button("💾 Save changes", key=f"v_ed_save_{lang}"):
                storage.save_cards(clean_cards(edited, "vocab"), lang, "vocab")
                st.rerun()
        else:
            st.info("No cards to edit yet.")


def render_grammar_tab(grammar, lang):
    """Parāda Gramatikas cilni (meklēšana, jauns likums, rediģēšana)."""
    action = st.segmented_control(
        "Grammar action",
        ["📋 Browse rules", "➕ Add rule", "✏️ Edit / Delete"],
        default="📋 Browse rules",
        key=f"gram_act_{lang}",
        label_visibility="collapsed",
    ) or "📋 Browse rules"

    if action == "📋 Browse rules":
        gq = st.text_input("🔎 Search rules", placeholder="Type rule or cheat sheet...", key=f"gram_q_{lang}")
        shown = []
        for g in grammar:
            r = str(g.get("rule") or "").lower()
            ch = str(g.get("cheat") or "").lower()
            if not gq or gq.lower() in r or gq.lower() in ch:
                shown.append(g)
        if shown:
            st.dataframe(shown, use_container_width=True)
        else:
            st.info("No grammar rules yet.")

    elif action == "➕ Add rule":
        g1, g2 = st.columns(2)
        rule = g1.text_input("Rule", key=f"g_rule_{lang}")
        cheat = g2.text_input("Cheat sheet", key=f"g_cheat_{lang}")
        g3, g4 = st.columns(2)
        phrase = g3.text_input("Example (optional)", key=f"g_phr_{lang}")
        phrase_tr = g4.text_input("Example translation (optional)", key=f"g_phrtr_{lang}")
        extra = st.text_area("Extra note (optional)", height=70, key=f"g_extra_{lang}")

        if st.button("💾 Save rule", key=f"g_save_{lang}"):
            if rule.strip() and cheat.strip():
                grammar.append(make_grammar_card(rule, cheat, phrase, phrase_tr, extra))
                storage.save_cards(grammar, lang, "grammar")
                st.rerun()

    else:
        if grammar:
            edited = st.data_editor(grammar, num_rows="dynamic", use_container_width=True, key=f"g_ed_{lang}")
            if st.button("💾 Save grammar changes", key=f"g_ed_save_{lang}"):
                storage.save_cards(clean_cards(edited, "grammar"), lang, "grammar")
                st.rerun()
        else:
            st.info("No grammar rules to edit yet.")


def show_deck_stats(title, items, stack_count=None):
    """Attēlo vienas kavas statusu rādītājus un progresa joslu."""
    s = Deck(items).stats()
    total = s["total"]
    learned = s["learned"]
    frozen = s["frozen"]

    st.markdown(f"#### {title}")
    metrics = []
    if stack_count is not None:
        metrics.append(("📌 In Stack", stack_count))
    metrics += [
        ("🟡 Learning", s["learning"]),
        ("❄️ Cryo", frozen),
        ("🔵 Learned", learned),
        ("🔁 Reviews", s["reviews"]),
    ]
    cols = st.columns(len(metrics))
    for col, (label, val) in zip(cols, metrics):
        col.metric(label, val)

    if total > 0:
        mastered = learned + frozen
        pct = int(round((mastered / total) * 100))
        st.progress(mastered / total, text=f"{pct}% mastered ({learned} learned · {frozen} cryo)")


def render_progress_tab(cards, cards_rev, grammar, stack, lang):
    """Parāda Progresa cilni ar dienas statistiku, 14 dienu grafiku un kavu pārskatu."""
    view = st.segmented_control(
        "Stats view",
        ["📈 Overview", "📘 Vocabulary", "📙 Grammar"],
        default="📈 Overview",
        key=f"stats_act_{lang}",
        label_visibility="collapsed",
    ) or "📈 Overview"

    if view == "📈 Overview":
        daily = storage.load_daily(lang)
        today_cnt = daily.get(date.today().isoformat(), 0)
        last7_cnt = 0
        for i in range(7):
            d = (date.today() - timedelta(days=i)).isoformat()
            last7_cnt += daily.get(d, 0)

        d1, d2 = st.columns(2)
        d1.metric("🔥 Today", today_cnt)
        d2.metric("📅 Last 7 days", last7_cnt)

        st.markdown("#### 📊 Reviews (last 14 days)")
        chart_data = {}
        for i in range(13, -1, -1):
            d = (date.today() - timedelta(days=i)).isoformat()
            chart_data[d] = daily.get(d, 0)
        st.bar_chart(chart_data)

        st.divider()
        show_deck_stats("📘 Vocabulary (Front: Word → Translation)", cards, stack_count=len(stack))
        st.divider()
        show_deck_stats("🔄 Vocabulary (Back: Translation → Word)", cards_rev)
        st.divider()
        show_deck_stats("📙 Grammar", grammar)

    elif view == "📘 Vocabulary":
        show_deck_stats("📘 Vocabulary (Front: Word → Translation)", cards, stack_count=len(stack))
        st.divider()
        show_deck_stats("🔄 Vocabulary (Back: Translation → Word)", cards_rev)
    else:
        show_deck_stats("📙 Grammar", grammar)
