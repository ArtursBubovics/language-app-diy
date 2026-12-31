import html
import json
import math
import streamlit.components.v1 as components

STACK_COLORS = [
    ("#fff3e0", "#fb8c00"),
    ("#e3f2fd", "#1e88e5"),
    ("#e8f5e9", "#43a047"),
    ("#f3e5f5", "#8e24aa"),
    ("#ffebee", "#e53935"),
]


def render_weekly_stack(stack, lang_code="es-ES"):
    if not stack:
        return

    cards_html = []
    heights = []

    for i, item in enumerate(stack):
        bg, bd = STACK_COLORS[i % len(STACK_COLORS)]
        phrase = str(item.get("phrase", "")).strip()
        note = str(item.get("note", "")).strip()
        pron = str(item.get("pron", "")).strip()
        example = str(item.get("example", "")).strip()

        details_parts = []
        if note:
            details_parts.append(f'<div class="d-note">{html.escape(note)}</div>')
        if pron:
            details_parts.append(f'<div class="d-row">🗣️ <b>Pronunciation:</b> {html.escape(pron)}</div>')
        if example:
            ex_esc = html.escape(example, quote=True)
            details_parts.append(
                f'<div class="d-row">💬 <b>Example:</b> {html.escape(example)} '
                f'<span class="s spk-ex" data-ex="{ex_esc}">🔊</span></div>'
            )

        has_details = bool(details_parts)
        hint_html = '<div class="hint">👁️ click to peek</div>' if has_details else ''
        details_html = (
            f'<div class="details" style="display:none;">{"".join(details_parts)}</div>'
            if has_details else ''
        )

        phrase_attr = html.escape(phrase, quote=True)
        cards_html.append(
            f'<div class="c" style="background:{bg};border-left:7px solid {bd}" data-t="{phrase_attr}">'
            f'  <div class="p"><span>{html.escape(phrase)}</span> <span class="s spk-btn" title="Listen">🔊</span></div>'
            f'  {hint_html}'
            f'  {details_html}'
            f'</div>'
        )
        h = 68 + 24 * math.ceil(max(1, len(phrase)) / 22)
        heights.append(h)

    est_height = sum(max(heights[j:j + 3]) + 14 for j in range(0, len(heights), 3)) if heights else 90

    page = """
<style>
body { margin: 0; padding: 2px 2px 0px 2px; font-family: system-ui, -apple-system, sans-serif; background: transparent; }
.g { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr)); gap: 10px; }
.c {
  border-radius: 12px; padding: 12px 14px; cursor: pointer; color: #1f1f1f;
  box-shadow: 0 1px 3px rgba(0,0,0,.12); min-width: 0; user-select: none;
  transition: transform .12s ease, box-shadow .15s ease;
}
.c:hover { box-shadow: 0 4px 10px rgba(0,0,0,.18); transform: translateY(-1px); }
.c:active { transform: scale(.99); }
.p {
  font-size: clamp(16px, 4vw, 20px); font-weight: 800; line-height: 1.25;
  overflow-wrap: anywhere; display: flex; align-items: center; justify-content: space-between; gap: 8px;
}
.s { font-size: 16px; opacity: .65; cursor: pointer; padding: 2px 6px; border-radius: 6px; transition: opacity .15s, background .15s; }
.s:hover { opacity: 1; background: rgba(0,0,0,.08); }
.hint { font-size: 11.5px; opacity: .62; margin-top: 6px; font-weight: 600; }
.details {
  margin-top: 9px; padding-top: 8px; border-top: 1px dashed rgba(0,0,0,.18);
  font-size: 13.5px; line-height: 1.45; animation: zfFade .16s ease;
}
@keyframes zfFade { from { opacity: 0; transform: translateY(-3px); } to { opacity: 1; transform: translateY(0); } }
.d-note { font-size: 14.5px; font-weight: 700; color: #1b5e20; margin-bottom: 4px; overflow-wrap: anywhere; }
.d-row { font-size: 12.5px; color: #222; margin-top: 3px; overflow-wrap: anywhere; }
</style>
<div class="g" id="g">__CARDS__</div>
<script>
function speak(e, text) {
  if (e) e.stopPropagation();
  try {
    window.speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance(text);
    u.lang = __LANG__;
    u.rate = 0.9;
    window.speechSynthesis.speak(u);
  } catch (err) {}
}

document.querySelectorAll('.spk-btn').forEach(function (b) {
  b.onclick = function (e) {
    e.stopPropagation();
    var card = b.closest('.c');
    if (card) speak(e, card.dataset.t);
  };
});

document.querySelectorAll('.spk-ex').forEach(function (b) {
  b.onclick = function (e) {
    e.stopPropagation();
    speak(e, b.dataset.ex);
  };
});

document.querySelectorAll('.c').forEach(function (c) {
  c.onclick = function (e) {
    var details = c.querySelector('.details');
    if (details) {
      var isHidden = details.style.display === 'none';
      details.style.display = isHidden ? 'block' : 'none';
      var hint = c.querySelector('.hint');
      if (hint) hint.innerHTML = isHidden ? '▲ hide' : '👁️ click to peek';
      fit();
    } else {
      speak(e, c.dataset.t);
    }
  };
});

var g = document.getElementById('g');
function fit() {
  try {
    if (window.frameElement) {
      window.frameElement.style.height = (document.body.scrollHeight + 2) + 'px';
    }
  } catch (e) {}
}
window.addEventListener('load', fit);
window.addEventListener('resize', fit);
if (window.ResizeObserver) { new ResizeObserver(fit).observe(g); }
setTimeout(fit, 80);
setTimeout(fit, 300);
</script>"""
    page = page.replace("__CARDS__", "".join(cards_html)).replace("__LANG__", json.dumps(lang_code))
    components.html(page, height=max(70, est_height), scrolling=False)


def render_speak_buttons(items, lang_code="es-ES"):
    items = [(lbl, str(txt).strip()) for lbl, txt in items if str(txt or "").strip()]
    if not items:
        return

    btns = "".join(
        f'<button class="b" data-i="{i}">{html.escape(lbl)}</button>'
        for i, (lbl, _) in enumerate(items)
    )
    texts = json.dumps([t for _, t in items], ensure_ascii=False).replace("</", r"<\/")
    page = f"""
<style>
body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: transparent; }}
.row {{ display: flex; gap: 8px; }}
.b {{
  flex: 1; min-height: 36px; padding: 6px 12px;
  border: 1px solid rgba(128,128,128,.26); border-radius: 10px;
  background: rgba(128,128,128,.08); color: #888;
  font-size: 13.5px; font-weight: 700; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  transition: all .15s ease; user-select: none;
}}
.b:hover {{ background: rgba(128,128,128,.18); border-color: rgba(128,128,128,.45); transform: translateY(-1px); }}
.b:active {{ transform: scale(.98); }}
@media (prefers-color-scheme: dark) {{ .b {{ color: #e2e8f0; }} }}
@media (prefers-color-scheme: light) {{ .b {{ color: #1f1f1f; }} }}
</style>
<div class="row">__BTNS__</div>
<script>
var T = __TEXTS__;
document.querySelectorAll('.b').forEach(function (b) {{
  b.onclick = function () {{
    try {{
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(T[+b.dataset.i]);
      u.lang = __LANG__;
      u.rate = 0.9;
      window.speechSynthesis.speak(u);
    }} catch (e) {{}}
    try {{ b.blur(); if (window.parent) window.parent.focus(); }} catch (e) {{}}
  }};
}});
window.addEventListener('keydown', function (e) {{
  try {{ if (window.parent && window.parent.__zfKeyHandler) window.parent.__zfKeyHandler(e); }} catch (err) {{}}
}}, true);
</script>"""
    page = page.replace("__BTNS__", btns).replace("__TEXTS__", texts).replace("__LANG__", json.dumps(lang_code))
    components.html(page, height=44, scrolling=False)


def enable_hotkeys():
    components.html(
        """
<script>
(function () {
  var p = window.parent;
  if (!p || !p.document) return;

  function clickVisibleBtn(text) {
    var btns = p.document.querySelectorAll('button');
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      if (b.offsetParent !== null && !b.disabled && (b.innerText || '').indexOf(text) > -1) {
        b.click();
        return true;
      }
    }
    return false;
  }

  p.__zfKeyHandler = function (e) {
    var t = e.target;
    var tag = ((t && t.tagName) || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select' || (t && t.isContentEditable)) return;
    if (p.document.querySelector('div[role="dialog"], div[data-testid="stPopoverBody"]')) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;

    if (e.code === 'Space') {
      if (clickVisibleBtn('Show translation') || clickVisibleBtn('Показать перевод') || clickVisibleBtn('Parādīt tulkojumu')) e.preventDefault();
    } else if (e.key === '1') {
      if (clickVisibleBtn('Hard') || clickVisibleBtn('Сложно') || clickVisibleBtn('Grūti')) e.preventDefault();
    } else if (e.key === '2') {
      if (clickVisibleBtn('Normal') || clickVisibleBtn('Норм') || clickVisibleBtn('Normāli')) e.preventDefault();
    } else if (e.key === '3') {
      if (clickVisibleBtn('Easy') || clickVisibleBtn('Легко') || clickVisibleBtn('Viegli')) e.preventDefault();
    }
  };

  if (!p.__zfHotkeysInstalled) {
    p.__zfHotkeysInstalled = true;
    p.document.addEventListener('keydown', function (e) {
      if (p.__zfKeyHandler) p.__zfKeyHandler(e);
    }, true);
  }
})();
</script>
""",
        height=0,
    )