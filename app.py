import html
import random
from datetime import date, timedelta
from pathlib import Path
import streamlit as st
import storage
import engine
import components_ui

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
SPEECH_CODES = {
    "es": "es-ES",
    "en": "en-GB",
    "lv": "lv-LV",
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

def render_card(deck, lang, kind, direction="Front: Word → Translation"):
    with st.container(border=True):
        if kind == "vocab":
            if direction.startswith("⇄"):
                if "mix_dir" not in st.session_state:
                    st.session_state["mix_dir"] = random.choice(["Front", "Back"])
                active_dir = st.session_state["mix_dir"]
            else:
                active_dir = "Front" if direction.startswith("Front") else "Back"

            dir_label = "Word → Translation" if active_dir == "Front" else "Translation → Word"
            prefix = "⇄ " if direction.startswith("⇄") else ""
            left_title = f"📘 Words · {prefix}{dir_label}"
        else:
            left_title = "📙 Grammar"

        if not deck:
            st.caption(left_title)
            st.info(f"No {kind} cards yet for this language.")
            return

        card = deck[0]
        status = card.get("status", "learning")
        weight = float(card.get("weight", 1.0))
        streak = int(card.get("streak", 0))
        star_days = int(card.get("star_days", 5)) or 5
        cryo_html = ""

        if status == "learned":
            status_cls = "is-learned"
            due_str = str(card.get("due_date", "")).strip()
            if due_str:
                try:
                    days_rem = (date.fromisoformat(due_str) - date.today()).days
                    due_lbl = "🔔 Due!" if days_rem <= 0 else f"📅 {days_rem}d"
                except ValueError:
                    due_lbl = "🔔 Due!"
            else:
                due_lbl = "🔔 Due!"
            badge = f"🔵 Learned ({due_lbl})"
        elif status == "frozen":
            status_cls = "is-frozen"
            thaw = int(card.get("thaw_progress", 0))
            badge = f"❄️ Cryo ({thaw}%)"
            cryo_html = (
                f'<div class="zf-cryo-bar">'
                f'  <div style="display:flex;justify-content:space-between;gap:8px;">'
                f'    <span>🌡️ Thawing: {thaw}% → 100%</span>'
                f'    <span>🏆 Safe: {star_days}d</span>'
                f'  </div>'
                f'  <div class="zf-cryo-track"><div class="zf-cryo-fill" style="width:{thaw}%;"></div></div>'
                f'</div>'
            )
        else:
            status_cls = "is-learning"
            badge = f"🟡 Learning ({streak}/3)"

        right_stats = f"{badge} | ⚡ x{weight:.1f} | Reviews: {card.get('reviews', 0)}"

        if kind == "vocab":
            if active_dir == "Front":
                question = card["word"]
                answer = card["translation"]
                pron = card.get("pron", "")
            else:
                question = card["translation"]
                answer = card["word"]
                pron = ""
        else:
            question = card["rule"]
            answer = card["cheat"]
            pron = ""

        pron_html = f'<div class="zf-study-pron">/ {html.escape(pron)} /</div>' if pron else ""
        st.markdown(
            f'<div class="zf-study-prompt {status_cls}">'
            f'  <div class="zf-study-meta"><span>{html.escape(left_title)}</span><span>{html.escape(right_stats)}</span></div>'
            f'  <div class="zf-study-word">{html.escape(question)}</div>'
            f'  {pron_html}'
            f'  {cryo_html}'
            f'</div>',
            unsafe_allow_html=True,
        )

        show_key = f"show_answer_{kind}"
        if show_key not in st.session_state:
            st.session_state[show_key] = False

        if st.session_state[show_key]:
            phrase_html = (
                f'<div class="zf-answer-phrase">💬 {html.escape(card["phrase"])}</div>'
                if card.get("phrase") else ""
            )
            st.markdown(
                f'<div class="zf-study-answer">'
                f'  <div class="zf-answer-main">{html.escape(answer)}</div>'
                f'  {phrase_html}'
                f'</div>',
                unsafe_allow_html=True,
            )

        offsets = engine.get_offsets(card, kind)
        if status == "frozen":
            thaw_now = int(card.get("thaw_progress", 0))
            easy_thaw = "🔥100%!" if thaw_now >= 75 else "🌡️+25%"
            btn_specs = [
                (f"🔴 Hard · 🃏+{offsets['hard']} · 🌡️-25%", "hard"),
                (f"🟡 Normal · 🃏+{offsets['norm']} · 🌡️0%", "norm"),
                (f"🟢 Easy · 🃏+{offsets['easy']} · {easy_thaw}", "easy"),
            ]
        else:
            btn_specs = [
                (f"🔴 Hard · 🃏+{offsets['hard']}", "hard"),
                (f"🟡 Normal · 🃏+{offsets['norm']}", "norm"),
                (f"🟢 Easy · 🃏+{offsets['easy']}", "easy"),
            ]

        col1, col2, col3 = st.columns(3)
        for col, (label, level) in zip((col1, col2, col3), btn_specs):
            if col.button(label, key=f"{level}_{kind}", use_container_width=True):
                deck = engine.rate_card(deck, level, kind)
                storage.save_cards(deck, lang, kind)
                storage.log_review(lang)
                st.session_state[show_key] = False
                if kind == "vocab":
                    st.session_state["mix_dir"] = random.choice(["Front", "Back"])
                st.rerun()

        if not st.session_state[show_key]:
            if st.button("👁️ Show translation", key=f"reveal_{kind}", use_container_width=True):
                st.session_state[show_key] = True
                st.rerun()


tab_dash, tab_stack, tab_vocab, tab_gram, tab_stats = st.tabs([
    "🎯 Dashboard", "📌 Weekly Stack", "📘 Vocabulary", "📙 Grammar", "📊 Progress"
])

with tab_dash:
    st_left, st_right = st.columns([6, 1.5], vertical_alignment="center")
    st_left.markdown(
        f'<div class="zf-hdr" style="margin-bottom:0;"><span>📌 WEEKLY STACK</span><small>{len(stack)} phrases · click to peek or 🔊</small></div>',
        unsafe_allow_html=True,
    )
    with st_right:
        with st.popover("⚙️ Stack", use_container_width=True):
            st_t1, st_t2, st_t3 = st.tabs(["🎓 Graduate", "➕ Add", "✏️ Edit"])

            with st_t1:
                st.caption("Select phrases to promote from Weekly Stack into your main Vocabulary deck as new cards (🟡 Learning).")
                if stack:
                    selected_indices = []
                    for i, item in enumerate(stack):
                        label = f"**{item['phrase']}** — {item.get('note', '')}"
                        if st.checkbox(label, key=f"stack_chk_{lang}_{i}"):
                            selected_indices.append(i)

                    act1, act2 = st.columns(2)
                    if act1.button(
                        f"🎓 Graduate ({len(selected_indices)})",
                        disabled=not selected_indices,
                        use_container_width=True,
                    ):
                        existing_words = {c.get("word", "").strip().lower() for c in cards}
                        for idx in selected_indices:
                            item = stack[idx]
                            phrase = item["phrase"].strip()
                            if phrase.lower() not in existing_words:
                                cards.append({
                                    "word": phrase,
                                    "translation": item.get("note", ""),
                                    "pron": item.get("pron", ""),
                                    "phrase": item.get("example", ""),
                                    "reviews": 0,
                                    "streak": 0,
                                    "status": "learning",
                                })
                                existing_words.add(phrase.lower())
                        stack = [item for i, item in enumerate(stack) if i not in selected_indices]
                        storage.save_cards(cards, lang, "vocab")
                        storage.save_cards(stack, lang, "stack")
                        st.rerun()

                    if act2.button(
                        f"🗑️ Delete ({len(selected_indices)})",
                        disabled=not selected_indices,
                        use_container_width=True,
                    ):
                        stack = [item for i, item in enumerate(stack) if i not in selected_indices]
                        storage.save_cards(stack, lang, "stack")
                        st.rerun()
                else:
                    st.info("Weekly stack is empty.")

            with st_t2:
                s_phrase = st.text_input("Phrase", key=f"stack_phrase_{lang}")
                s_note = st.text_input("Translation / Note", key=f"stack_note_{lang}")
                s_pron = st.text_input("Pronunciation (optional)", key=f"stack_pron_{lang}")
                s_ex = st.text_input("Example sentence (optional)", key=f"stack_ex_{lang}")
                if st.button("➕ Add to stack", use_container_width=True):
                    if s_phrase:
                        stack.append({
                            "phrase": s_phrase,
                            "note": s_note,
                            "pron": s_pron,
                            "example": s_ex,
                            "status": "stack",
                        })
                        storage.save_cards(stack, lang, "stack")
                        st.rerun()

            with st_t3:
                if stack:
                    edited_stack = st.data_editor(
                        stack,
                        num_rows="dynamic",
                        use_container_width=True,
                        key=f"stack_ed_{lang}",
                    )
                    if st.button("💾 Save stack", use_container_width=True):
                        storage.save_cards(edited_stack, lang, "stack")
                        st.rerun()
                else:
                    st.info("Nothing to edit yet.")

    if stack:
        components_ui.render_weekly_stack(stack, SPEECH_CODES.get(lang, "es-ES"))
    else:
        st.caption("No focus phrases yet — click **⚙️ Stack** on the right to add your first one.")

    top_left, top_right = st.columns([6, 1.5], vertical_alignment="center")
    with top_right:
        with st.popover("⚙️ Settings", use_container_width=True):
            mode = st.radio("Mode", ["📘 Words", "📙 Grammar", "⚡ Both"], key="study_mode")
            if mode != "📙 Grammar":
                direction = st.radio(
                    "Direction",
                    ["Front: Word → Translation", "Back: Translation → Word", "⇄ Random"],
                    key="study_dir",
                )
            else:
                direction = "Front: Word → Translation"

    if mode == "📘 Words":
        render_card(cards, lang, "vocab", direction)
    elif mode == "📙 Grammar":
        render_card(grammar, lang, "grammar")
    else:
        left_col, right_col = st.columns(2)
        with left_col:
            render_card(cards, lang, "vocab", direction)
        with right_col:
            render_card(grammar, lang, "grammar")


with tab_stack:
    stack_action = st.segmented_control(
        "Stack action",
        ["📋 View & Graduate", "➕ Add phrase", "✏️ Edit table"],
        default="📋 View & Graduate",
        key=f"stack_act_{lang}",
        label_visibility="collapsed",
    ) or "📋 View & Graduate"

    if stack_action == "📋 View & Graduate":
        st.caption("Select phrases to promote from Weekly Stack into your main Vocabulary deck as 🟡 Learning.")
        if stack:
            sel_tab_idx = []
            for i, item in enumerate(stack):
                row_lbl = f"**{item['phrase']}** — {item.get('note', '')}"
                if st.checkbox(row_lbl, key=f"tab_stack_chk_{lang}_{i}"):
                    sel_tab_idx.append(i)

            b1, b2 = st.columns(2)
            if b1.button(
                f"🎓 Graduate selected to Vocabulary ({len(sel_tab_idx)})",
                disabled=not sel_tab_idx,
                key=f"tab_stack_grad_{lang}",
                use_container_width=True,
            ):
                existing_words = {c.get("word", "").strip().lower() for c in cards}
                for idx in sel_tab_idx:
                    item = stack[idx]
                    phrase = item["phrase"].strip()
                    if phrase.lower() not in existing_words:
                        cards.append({
                            "word": phrase,
                            "translation": item.get("note", ""),
                            "pron": item.get("pron", ""),
                            "phrase": item.get("example", ""),
                            "reviews": 0,
                            "streak": 0,
                            "status": "learning",
                        })
                        existing_words.add(phrase.lower())
                stack = [item for i, item in enumerate(stack) if i not in sel_tab_idx]
                storage.save_cards(cards, lang, "vocab")
                storage.save_cards(stack, lang, "stack")
                st.rerun()

            if b2.button(
                f"🗑️ Delete selected ({len(sel_tab_idx)})",
                disabled=not sel_tab_idx,
                key=f"tab_stack_del_{lang}",
                use_container_width=True,
            ):
                stack = [item for i, item in enumerate(stack) if i not in sel_tab_idx]
                storage.save_cards(stack, lang, "stack")
                st.rerun()
        else:
            st.info("Weekly stack is empty. Switch to **➕ Add phrase** to add your first one!")

    elif stack_action == "➕ Add phrase":
        c_s1, c_s2 = st.columns(2)
        ts_phrase = c_s1.text_input("Phrase", key=f"tab_stack_phrase_{lang}")
        ts_note = c_s2.text_input("Translation / Note", key=f"tab_stack_note_{lang}")
        c_s3, c_s4 = st.columns(2)
        ts_pron = c_s3.text_input("Pronunciation (optional)", key=f"tab_stack_pron_{lang}")
        ts_ex = c_s4.text_input("Example sentence (optional)", key=f"tab_stack_ex_{lang}")
        if st.button("➕ Add phrase", key=f"tab_stack_add_{lang}"):
            if ts_phrase:
                stack.append({
                    "phrase": ts_phrase,
                    "note": ts_note,
                    "pron": ts_pron,
                    "example": ts_ex,
                    "status": "stack",
                })
                storage.save_cards(stack, lang, "stack")
                st.rerun()

    else:
        if stack:
            ed_tab_stack = st.data_editor(
                stack,
                num_rows="dynamic",
                use_container_width=True,
                key=f"tab_stack_ed_{lang}",
            )
            if st.button("💾 Save Weekly Stack", key=f"tab_stack_save_{lang}"):
                storage.save_cards(ed_tab_stack, lang, "stack")
                st.rerun()
        else:
            st.info("Nothing to edit yet.")


with tab_vocab:
    vocab_action = st.segmented_control(
        "Vocab action",
        ["📋 Browse & Search", "➕ Add card", "✏️ Edit / Delete"],
        default="📋 Browse & Search",
        key=f"vocab_act_{lang}",
        label_visibility="collapsed",
    ) or "📋 Browse & Search"

    if vocab_action == "📋 Browse & Search":
        q = st.text_input("🔎 Search", placeholder="Type word or translation...", key=f"vocab_q_{lang}")
        if q:
            shown = [
                c for c in cards
                if q.lower() in c.get("word", "").lower() or q.lower() in c.get("translation", "").lower()
            ]
        else:
            shown = cards
        if shown:
            st.dataframe(shown, use_container_width=True)
        else:
            st.info("No vocabulary cards found.")

    elif vocab_action == "➕ Add card":
        v1, v2 = st.columns(2)
        new_word = v1.text_input("Word", key=f"v_word_{lang}")
        new_tr = v2.text_input("Translation", key=f"v_tr_{lang}")
        v3, v4 = st.columns(2)
        new_pron = v3.text_input("Pronunciation (optional)", key=f"v_pron_{lang}")
        new_phrase = v4.text_input("Phrase (optional)", key=f"v_phr_{lang}")

        if st.button("💾 Save", key=f"v_save_{lang}"):
            if new_word and new_tr:
                new_card = {
                    "word": new_word,
                    "translation": new_tr,
                    "pron": new_pron,
                    "phrase": new_phrase,
                    "reviews": 0,
                    "streak": 0,
                    "status": "learning",
                }
                cards.append(new_card)
                storage.save_cards(cards, lang, "vocab")
                st.rerun()

    else:
        if cards:
            edited = st.data_editor(cards, num_rows="dynamic", use_container_width=True, key=f"v_ed_{lang}")
            if st.button("💾 Save changes", key=f"v_ed_save_{lang}"):
                storage.save_cards(edited, lang, "vocab")
                st.rerun()
        else:
            st.info("No cards to edit yet.")


with tab_gram:
    gram_action = st.segmented_control(
        "Grammar action",
        ["📋 Browse rules", "➕ Add rule", "✏️ Edit / Delete"],
        default="📋 Browse rules",
        key=f"gram_act_{lang}",
        label_visibility="collapsed",
    ) or "📋 Browse rules"

    if gram_action == "📋 Browse rules":
        gq = st.text_input("🔎 Search rules", placeholder="Type rule or cheat sheet...", key=f"gram_q_{lang}")
        if gq:
            g_shown = [
                g for g in grammar
                if gq.lower() in g.get("rule", "").lower() or gq.lower() in g.get("cheat", "").lower()
            ]
        else:
            g_shown = grammar
        if g_shown:
            st.dataframe(g_shown, use_container_width=True)
        else:
            st.info("No grammar rules yet. Switch to **➕ Add rule** to create one!")

    elif gram_action == "➕ Add rule":
        g_rule = st.text_input("Rule", key=f"g_rule_{lang}")
        g_cheat = st.text_input("Cheat sheet", key=f"g_cheat_{lang}")
        g_phrase = st.text_input("Example", key=f"g_phr_{lang}")

        if st.button("💾 Save rule", key=f"g_save_{lang}"):
            if g_rule and g_cheat:
                new_rule = {
                    "rule": g_rule,
                    "cheat": g_cheat,
                    "phrase": g_phrase,
                    "reviews": 0,
                    "streak": 0,
                    "status": "learning",
                }
                grammar.append(new_rule)
                storage.save_cards(grammar, lang, "grammar")
                st.rerun()

    else:
        if grammar:
            ed_gram = st.data_editor(grammar, num_rows="dynamic", use_container_width=True, key=f"g_ed_{lang}")
            if st.button("💾 Save grammar changes", key=f"g_ed_save_{lang}"):
                storage.save_cards(ed_gram, lang, "grammar")
                st.rerun()
        else:
            st.info("No grammar rules to edit yet.")


with tab_stats:
    stats_view = st.segmented_control(
        "Stats view",
        ["📈 Overview", "📘 Vocabulary", "📙 Grammar"],
        default="📈 Overview",
        key=f"stats_act_{lang}",
        label_visibility="collapsed",
    ) or "📈 Overview"

    def _show_deck_stats(title, items, stack_count=None):
        total = len(items)
        learned = sum(1 for c in items if c.get("status") == "learned")
        frozen = sum(1 for c in items if c.get("status") == "frozen")
        learning = total - learned - frozen
        reviews = sum(c.get("reviews", 0) for c in items)
        st.markdown(f"#### {title}")
        if stack_count is not None:
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("📌 In Stack", stack_count)
            m2.metric("🟡 Learning", learning)
            m3.metric("❄️ Cryo", frozen)
            m4.metric("🔵 Learned", learned)
            m5.metric("🔁 Reviews", reviews)
        else:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("🟡 Learning", learning)
            m2.metric("❄️ Cryo", frozen)
            m3.metric("🔵 Learned", learned)
            m4.metric("🔁 Reviews", reviews)
        if total > 0:
            mastered = learned + frozen
            pct = int(round((mastered / total) * 100))
            st.progress(mastered / total, text=f"{pct}% mastered ({learned} learned · {frozen} cryo)")

    if stats_view == "📈 Overview":
        daily = storage.load_daily(lang)
        today_s = date.today().isoformat()
        today_cnt = daily.get(today_s, 0)
        last7_cnt = sum(
            daily.get((date.today() - timedelta(days=i)).isoformat(), 0)
            for i in range(7)
        )

        d1, d2 = st.columns(2)
        d1.metric("🔥 Today", today_cnt)
        d2.metric("📅 Last 7 days", last7_cnt)

        st.markdown("#### 📊 Reviews (last 14 days)")
        days_14 = [(date.today() - timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
        chart_data = {d[5:]: daily.get(d, 0) for d in days_14}
        st.bar_chart(chart_data)

        st.divider()
        _show_deck_stats("📘 Vocabulary", cards, stack_count=len(stack))
        st.divider()
        _show_deck_stats("📙 Grammar", grammar)
    elif stats_view == "📘 Vocabulary":
        _show_deck_stats("📘 Vocabulary", cards, stack_count=len(stack))
    else:
        _show_deck_stats("📙 Grammar", grammar)