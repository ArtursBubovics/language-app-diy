import html
import random
from datetime import date
import streamlit as st
from core import engine, i18n, storage
from core.models import Card, clean_cards, is_date_due, make_vocab_card
from ui import components_ui


def card_matches_filter(card, status_filter):
    """Pārbauda, vai kartīte atbilst izvēlētajam rindas filtram."""
    if status_filter == "🌐 All":
        return True
    st_val = card.get("status", "learning")
    if status_filter == "🟡 Learning":
        return st_val == "learning"
    if status_filter == "❄️ Cryo":
        return st_val == "frozen"
    if status_filter == "🔵 Learned":
        return st_val == "learned"
    if status_filter == "🔔 Due":
        return engine.is_card_due(card)
    return True


def _reset_filter():
    st.session_state["study_filter"] = "🌐 All"


def find_reviews(deck, word_lower):
    for c in deck:
        if str(c.get("word") or "").strip().lower() == word_lower:
            return int(c.get("reviews") or 0)
    return 0


def graduate_stack_items(cards, stack, selected_indices, lang):
    """Pārceļ izvēlētās frāzes no Nedēļas steka uz vārdnīcu ar statusu Learning."""
    existing = {str(c.get("word", "")).strip().lower() for c in cards}

    for idx in selected_indices:
        item = stack[idx]
        phrase = item["phrase"].strip()
        if phrase.lower() not in existing:
            cards.append(make_vocab_card(
                phrase,
                item.get("note", ""),
                item.get("pron", ""),
                item.get("example", ""),
            ))
            existing.add(phrase.lower())

    new_stack = [item for i, item in enumerate(stack) if i not in selected_indices]
    storage.save_cards(cards, lang, "vocab")
    storage.save_cards(new_stack, lang, "stack")


def render_card(deck, cards, cards_rev, lang, kind, ui_lang, speech_code, direction, status_filter):
    """Parāda aktīvo mācību kartīti, atbildi, novērtēšanas pogas un izrunu."""
    with st.container(border=True):
        is_vocab = kind in ("vocab", "vocab_rev")
        if is_vocab:
            active_dir = "Back" if kind == "vocab_rev" else "Front"
            dir_label = "Word → Translation" if active_dir == "Front" else "Translation → Word"
            prefix = "⇄ " if direction.startswith("⇄") else ""
            icon = "📘" if active_dir == "Front" else "🔄"
            left_title = f"{icon} Words · {prefix}{dir_label}"
        else:
            active_dir = "Front"
            left_title = "📙 Grammar"

        if status_filter != "🌐 All":
            left_title += f" · {status_filter}"

        if not deck:
            st.caption(left_title)
            st.info("No cards yet.")
            return

        matching = [i for i, c in enumerate(deck) if card_matches_filter(c, status_filter)]
        if not matching:
            st.caption(left_title)
            st.info(f"No cards for {status_filter}.")
            st.button("🌐 Show all", key=f"reset_flt_{kind}", on_click=_reset_filter)
            return

        target_idx = matching[0]
        card = deck[target_idx]
        c_obj = Card(card)
        status = c_obj.status
        weight = c_obj.weight
        streak = c_obj.streak
        star_days = c_obj.star_days
        cryo_html = ""

        if status == "learned":
            status_cls = "is-learned"
            due_str = str(card.get("due_date", "")).strip()
            due_lbl = "🔔 Due!"
            if due_str:
                try:
                    days_rem = (date.fromisoformat(due_str) - date.today()).days
                    if days_rem > 0:
                        due_lbl = f"📅 {days_rem}d"
                except ValueError:
                    pass
            badge = f"🔵 Learned ({due_lbl})"

        elif status == "frozen":
            status_cls = "is-frozen"
            thaw = c_obj.thaw_progress
            thaw_int = c_obj.thaw_interval
            thaw_coeff = c_obj.thaw_coeff
            thaw_due = is_date_due(c_obj.next_thaw_date)
            thaw_state = "🔔 Ready to warm" if thaw_due else f"⏸️ Next: {c_obj.next_thaw_date}"
            badge = f"❄️ Cryo ({thaw}%)"
            cryo_html = (
                f'<div class="app-cryo-bar">'
                f'  <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;">'
                f'    <span>🌡️ Thawing: {thaw}% → 100% <small style="opacity:0.75;">(step {thaw_int}d · x{thaw_coeff:.1f})</small></span>'
                f'    <span>🏆 Safe: {star_days}d · {html.escape(thaw_state)}</span>'
                f'  </div>'
                f'  <div class="app-cryo-track"><div class="app-cryo-fill" style="width:{thaw}%;"></div></div>'
                f'</div>'
            )

        else:
            status_cls = "is-learning"
            badge = f"🟡 Learning ({streak}/3)"

        if is_vocab:
            w_key = str(card.get("word", "")).strip().lower()
            f_rev = find_reviews(cards, w_key)
            b_rev = find_reviews(cards_rev, w_key)
            right_stats = f"{badge} | ⚡ x{weight:.1f} | 📘 {f_rev} · 🔄 {b_rev}"
        else:
            right_stats = f"{badge} | ⚡ x{weight:.1f} | Reviews: {card.get('reviews', 0)}"

        if is_vocab:
            if active_dir == "Front":
                question = str(card.get("word") or "")
                answer = str(card.get("translation") or "")
                pron = str(card.get("pron") or "")
            else:
                question = str(card.get("translation") or "")
                answer = str(card.get("word") or "")
                pron = ""
        else:
            question = str(card.get("rule") or "")
            answer = str(card.get("cheat") or "")
            pron = ""

        pron_html = f'<div class="app-study-pron">/ {html.escape(pron)} /</div>' if pron else ""
        st.markdown(
            f'<div class="app-study-prompt {status_cls}">'
            f'  <div class="app-study-meta"><span>{html.escape(left_title)}</span><span>{html.escape(right_stats)}</span></div>'
            f'  <div class="app-study-word">{html.escape(question)}</div>'
            f'  {pron_html}{cryo_html}'
            f'</div>',
            unsafe_allow_html=True,
        )

        show_key = f"show_answer_{lang}_{kind}"
        if show_key not in st.session_state:
            st.session_state[show_key] = False

        if st.session_state[show_key]:
            parts = [f'<div class="app-answer-main">{html.escape(answer)}</div>']
            if is_vocab and active_dir == "Back" and card.get("pron"):
                parts.append(f'<div class="app-study-pron">/ {html.escape(card["pron"])} /</div>')
            if card.get("phrase"):
                parts.append(f'<div class="app-answer-phrase">💬 {html.escape(card["phrase"])}</div>')
            if card.get("phrase_tr"):
                parts.append(f'<div class="app-answer-phrase-tr">↳ {html.escape(card["phrase_tr"])}</div>')
            if card.get("extra"):
                parts.append(f'<div class="app-answer-extra">💡 {html.escape(card["extra"])}</div>')
            st.markdown(f'<div class="app-study-answer">{"".join(parts)}</div>', unsafe_allow_html=True)

        offsets = engine.get_offsets(card, kind)
        lbl_hard = i18n.t(ui_lang, "hard")
        lbl_norm = i18n.t(ui_lang, "norm")
        lbl_easy = i18n.t(ui_lang, "easy")

        if status == "frozen":
            thaw_now = c_obj.thaw_progress
            easy_thaw = "🔥100%!" if thaw_now >= 75 else "🌡️+25%"
            buttons = [
                (f"{lbl_hard} · 📍+{offsets['hard']} · 🌡️-25%", "hard"),
                (f"{lbl_norm} · 📍+{offsets['norm']} · 🌡️0%", "norm"),
                (f"{lbl_easy} · 📍+{offsets['easy']} · {easy_thaw}", "easy"),
            ]
        else:
            buttons = [
                (f"{lbl_hard} · 📍+{offsets['hard']}", "hard"),
                (f"{lbl_norm} · 📍+{offsets['norm']}", "norm"),
                (f"{lbl_easy} · 📍+{offsets['easy']}", "easy"),
            ]

        cols = st.columns(3)
        for i in range(3):
            label, level = buttons[i]
            if cols[i].button(label, key=f"{level}_{kind}", use_container_width=True):
                deck, toast_msg = engine.rate_card(deck, level, kind, target_idx=target_idx)
                storage.save_cards(deck, lang, kind)
                storage.log_review(lang)
                st.session_state[show_key] = False
                if toast_msg:
                    st.session_state["_toast"] = toast_msg
                if is_vocab and direction.startswith("⇄"):
                    st.session_state["mix_dir"] = random.choice(["Front", "Back"])
                st.rerun()

        if not st.session_state[show_key]:
            if st.button(i18n.t(ui_lang, "show_translation"), key=f"reveal_{kind}", use_container_width=True):
                st.session_state[show_key] = True
                st.rerun()

        if is_vocab:
            if active_dir == "Front" or st.session_state[show_key]:
                components_ui.render_speak_buttons(
                    [("🔊 Word", card.get("word", "")), ("🔊 Phrase", card.get("phrase", ""))],
                    speech_code,
                )
        elif card.get("phrase"):
            components_ui.render_speak_buttons([("🔊 Example", card.get("phrase", ""))], speech_code)


def render_quick_edit_form(deck, cards, cards_rev, lang, kind, status_filter):
    """Parāda ātrās rediģēšanas un dzēšanas formu aktīvajai kartītei."""
    matching = [i for i, c in enumerate(deck) if card_matches_filter(c, status_filter)]
    if not matching:
        st.info(f"No active {kind} card to edit.")
        return

    idx = matching[0]
    card = deck[idx]
    is_vocab = kind in ("vocab", "vocab_rev")
    sig = f"{card.get('word', '')}|{card.get('rule', '')}"
    uid = f"{lang}_{kind}_{idx}_{abs(hash(sig)) % 100000}"

    if is_vocab:
        ew = st.text_input("Word", value=str(card.get("word") or ""), key=f"qe_w_{uid}")
        et = st.text_input("Translation", value=str(card.get("translation") or ""), key=f"qe_t_{uid}")
        epr = st.text_input("Pronunciation", value=str(card.get("pron") or ""), key=f"qe_pr_{uid}")
        eph = st.text_input("Phrase", value=str(card.get("phrase") or ""), key=f"qe_ph_{uid}")
        ephtr = st.text_input("Phrase translation", value=str(card.get("phrase_tr") or ""), key=f"qe_phtr_{uid}")
        eex = st.text_area("Extra note", value=str(card.get("extra") or ""), height=70, key=f"qe_ex_{uid}")
    else:
        er = st.text_input("Rule", value=str(card.get("rule") or ""), key=f"qe_r_{uid}")
        ec = st.text_input("Cheat sheet", value=str(card.get("cheat") or ""), key=f"qe_c_{uid}")
        eph = st.text_input("Example", value=str(card.get("phrase") or ""), key=f"qe_gph_{uid}")
        ephtr = st.text_input("Example translation", value=str(card.get("phrase_tr") or ""), key=f"qe_gphtr_{uid}")
        eex = st.text_area("Extra note", value=str(card.get("extra") or ""), height=70, key=f"qe_gex_{uid}")

    b1, b2 = st.columns(2)
    if b1.button("💾 Save", key=f"qe_save_{uid}", use_container_width=True):
        if is_vocab:
            old_key = str(card.get("word") or "").strip().lower()
            updates = {
                "word": ew.strip(),
                "translation": et.strip(),
                "pron": epr.strip(),
                "phrase": eph.strip(),
                "phrase_tr": ephtr.strip(),
                "extra": eex.strip(),
            }
            for target_deck in (cards, cards_rev):
                for item in target_deck:
                    if str(item.get("word") or "").strip().lower() == old_key:
                        item.update(updates)
            storage.save_cards(cards, lang, "vocab")
            storage.save_cards(cards_rev, lang, "vocab_rev")
        else:
            card["rule"] = er.strip()
            card["cheat"] = ec.strip()
            card["phrase"] = eph.strip()
            card["phrase_tr"] = ephtr.strip()
            card["extra"] = eex.strip()
            storage.save_cards(deck, lang, "grammar")
        st.rerun()

    if b2.button("🗑️ Delete", key=f"qe_del_{uid}", use_container_width=True):
        if is_vocab:
            old_key = str(card.get("word") or "").strip().lower()
            new_cards = [c for c in cards if str(c.get("word") or "").strip().lower() != old_key]
            new_rev = [c for c in cards_rev if str(c.get("word") or "").strip().lower() != old_key]
            storage.save_cards(new_cards, lang, "vocab")
            storage.save_cards(new_rev, lang, "vocab_rev")
        else:
            deck.pop(idx)
            storage.save_cards(deck, lang, "grammar")
        st.session_state[f"show_answer_{lang}_{kind}"] = False
        st.rerun()


def render_weekly_stack_section(cards, stack, lang, speech_code):
    """Parāda Nedēļas steka joslu, pārvaldības izvēlni un interaktīvās kartītes."""
    left, right = st.columns([6, 1.5], vertical_alignment="center")
    left.markdown(
        f'<div class="app-hdr" style="margin-bottom:0;"><span>📌 WEEKLY STACK</span><small>{len(stack)} phrases · click to peek or 🔊</small></div>',
        unsafe_allow_html=True,
    )

    with right:
        with st.popover("⚙️ Stack", use_container_width=True):
            t1, t2, t3 = st.tabs(["🎓 Graduate", "➕ Add", "✏️ Edit"])

            with t1:
                st.caption("Select phrases to move into Vocabulary as 🟡 Learning.")
                if stack:
                    selected = []
                    for i, item in enumerate(stack):
                        label = f"**{item['phrase']}** — {item.get('note', '')}"
                        if st.checkbox(label, key=f"stack_chk_{lang}_{i}"):
                            selected.append(i)

                    c1, c2 = st.columns(2)
                    if c1.button(f"🎓 Graduate ({len(selected)})", disabled=not selected, use_container_width=True):
                        graduate_stack_items(cards, stack, selected, lang)
                        st.rerun()
                    if c2.button(f"🗑️ Delete ({len(selected)})", disabled=not selected, use_container_width=True):
                        new_stack = [item for i, item in enumerate(stack) if i not in selected]
                        storage.save_cards(new_stack, lang, "stack")
                        st.rerun()
                else:
                    st.info("Weekly stack is empty.")

            with t2:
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

            with t3:
                if stack:
                    edited = st.data_editor(stack, num_rows="dynamic", use_container_width=True, key=f"stack_ed_{lang}")
                    if st.button("💾 Save stack", use_container_width=True):
                        storage.save_cards(clean_cards(edited, "stack"), lang, "stack")
                        st.rerun()
                else:
                    st.info("Nothing to edit yet.")

    if stack:
        components_ui.render_weekly_stack(stack, speech_code)
    else:
        st.caption("Stack is empty.")


def render_study_section(cards, cards_rev, grammar, lang, ui_lang, speech_code):
    """Parāda mācīšanās iestatījumus, aktīvo kartīti un ieslēdz īsinājumtaustiņus."""
    _, top_edit, top_right = st.columns([5, 1.3, 1.3], vertical_alignment="center")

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
            st.divider()
            status_filter = st.radio(
                "Queue filter",
                ["🌐 All", "🟡 Learning", "❄️ Cryo", "🔵 Learned", "🔔 Due"],
                key="study_filter",
            )

    if mode != "📙 Grammar":
        if direction.startswith("⇄"):
            if "mix_dir" not in st.session_state:
                st.session_state["mix_dir"] = random.choice(["Front", "Back"])
            vocab_kind = "vocab" if st.session_state["mix_dir"] == "Front" else "vocab_rev"
        else:
            vocab_kind = "vocab" if direction.startswith("Front") else "vocab_rev"
        vocab_deck = cards if vocab_kind == "vocab" else cards_rev
    else:
        vocab_kind = "vocab"
        vocab_deck = cards

    with top_edit:
        with st.popover("✏️ Edit", use_container_width=True):
            if mode == "📘 Words":
                render_quick_edit_form(vocab_deck, cards, cards_rev, lang, vocab_kind, status_filter)
            elif mode == "📙 Grammar":
                render_quick_edit_form(grammar, cards, cards_rev, lang, "grammar", status_filter)
            else:
                et1, et2 = st.tabs(["📘 Word", "📙 Grammar"])
                with et1:
                    render_quick_edit_form(vocab_deck, cards, cards_rev, lang, vocab_kind, status_filter)
                with et2:
                    render_quick_edit_form(grammar, cards, cards_rev, lang, "grammar", status_filter)

    if mode == "📘 Words":
        render_card(vocab_deck, cards, cards_rev, lang, vocab_kind, ui_lang, speech_code, direction, status_filter)
    elif mode == "📙 Grammar":
        render_card(grammar, cards, cards_rev, lang, "grammar", ui_lang, speech_code, direction, status_filter)
    else:
        c1, c2 = st.columns(2)
        with c1:
            render_card(vocab_deck, cards, cards_rev, lang, vocab_kind, ui_lang, speech_code, direction, status_filter)
        with c2:
            render_card(grammar, cards, cards_rev, lang, "grammar", ui_lang, speech_code, direction, status_filter)

    st.caption(i18n.t(ui_lang, "shortcuts_hint"))
    components_ui.enable_hotkeys()
