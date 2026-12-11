import hmac
import html
import os

import pandas as pd
import streamlit as st

from answer import build_answer
from config import KB_PATH, REFUSAL_MESSAGE, REQUIRED_COLUMNS
from retrieval import Retriever, load_kb
from security import (is_injection, is_out_of_scope, is_suspicious_passage,
                      mask_pii, safe_text, sanitize_query)

st.set_page_config(page_title="Licence Sahulat", layout="centered",
                   initial_sidebar_state="expanded")

GREEN = "#01572C"
DARK = "#013A1D"
MID = "#1f8a52"

# ---------- Styling (static CSS only; no user content is ever inserted here) ----------
st.markdown(
    f"""
<style>
/* Top bar: keep Streamlit's header (it holds the sidebar button), just recolour it */
header[data-testid="stHeader"] {{background: {DARK};}}
header[data-testid="stHeader"] button,
header[data-testid="stHeader"] svg,
header[data-testid="stHeader"] span {{color: #ffffff !important; fill: #ffffff;}}
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"], #MainMenu, footer {{display: none !important;}}

.block-container {{max-width: 900px; padding-top: 4.2rem !important; padding-bottom: 3rem;}}
html, body, [class*="css"] {{font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;}}

/* Page header card */
.header {{
    background: #fff; border-radius: 18px; padding: 20px 24px; margin-bottom: 20px;
    border: 1px solid #dbe5de; border-bottom: 4px solid {GREEN};
    display: flex; align-items: center; gap: 18px; box-shadow: 0 4px 16px rgba(1,58,29,.08);
}}
.header .title {{font-size: 1.6rem; font-weight: 700; color: {DARK}; line-height: 1.15;}}
.header .subtitle {{font-size: .92rem; color: #4b5d52; margin-top: 3px;}}
.crest {{flex: 0 0 auto;}}

/* Stat tiles */
.tiles {{display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 22px;}}
.tile {{
    background: #fff; border: 1px solid #dbe5de; border-top: 3px solid {GREEN};
    border-radius: 14px; padding: 14px 16px;
}}
.tile .k {{font-size: .72rem; text-transform: uppercase; letter-spacing: .07em; color: #5a6c61;}}
.tile .v {{font-size: 1.02rem; font-weight: 600; color: {DARK}; margin-top: 4px;}}

.section {{
    font-size: .78rem; text-transform: uppercase; letter-spacing: .09em; font-weight: 700;
    color: {GREEN}; margin: 8px 0 10px 0; border-bottom: 1px solid #dbe5de; padding-bottom: 6px;
}}

/* Answer and notice cards */
.card {{
    background: #fff; border: 1px solid #dbe5de; border-left: 5px solid {GREEN};
    border-radius: 14px; padding: 18px 22px; box-shadow: 0 3px 12px rgba(1,58,29,.07);
    line-height: 1.65; color: #14231A; font-size: 1rem;
}}
.card .label {{font-size: .72rem; text-transform: uppercase; letter-spacing: .09em; color: {GREEN};
    font-weight: 700; margin-bottom: 8px;}}
.card .src {{margin-top: 14px; padding-top: 12px; border-top: 1px dashed #cfdcd3;
    font-size: .84rem; color: #4b5d52;}}
.chip {{display: inline-block; background: {GREEN}; color: #fff; font-weight: 600;
    padding: 2px 10px; border-radius: 999px; font-size: .78rem; margin-right: 8px;}}
.notice {{background: #fff8e6; border: 1px solid #f0d58a; border-left: 5px solid #c99a06;
    border-radius: 14px; padding: 14px 20px; color: #5c4400; line-height: 1.6;}}
.blocked {{background: #fdf1f1; border: 1px solid #f0b9b9; border-left: 5px solid #b42318;
    border-radius: 14px; padding: 14px 20px; color: #6b1a14; line-height: 1.6;}}
.notice .label, .blocked .label {{font-size: .72rem; text-transform: uppercase;
    letter-spacing: .09em; font-weight: 700; margin-bottom: 6px;}}

/* Rounded components */
[data-testid="stChatMessage"] {{background: transparent; border: none; padding: .35rem 0;}}
[data-testid="stChatInput"] {{border: 1px solid {GREEN}; border-radius: 16px; overflow: hidden;}}
[data-testid="stExpander"] {{border: 1px solid #dbe5de; border-radius: 14px; background: #fff; overflow: hidden;}}
[data-testid="stTextInput"] input {{border-radius: 10px;}}
[data-testid="stDataFrame"], [data-testid="stDataEditor"] {{
    border: 1px solid #cfdcd3; border-radius: 16px; overflow: hidden;
    box-shadow: 0 3px 12px rgba(1,58,29,.07);
}}
[data-testid="stAlert"] {{border-radius: 14px;}}

/* Buttons */
.stButton > button {{
    background: #fff; color: {GREEN}; border: 1px solid {GREEN}; border-radius: 12px;
    font-weight: 600; padding: .55rem .9rem; transition: all .15s ease;
}}
.stButton > button:hover {{background: {GREEN}; color: #fff; border-color: {GREEN};}}
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] {{
    background: {GREEN}; color: #fff;
}}

/* Sidebar: native position and behaviour, green colour, rounded outer edge */
section[data-testid="stSidebar"] {{
    background: {DARK}; border-radius: 0 24px 24px 0; overflow: hidden;
}}
section[data-testid="stSidebar"] > div {{background: {DARK};}}
[data-testid="stSidebar"] * {{color: #e6f1ea !important;}}
[data-testid="stSidebar"] hr {{border-color: #2f6b4a;}}
[data-testid="stSidebar"] .stButton > button {{
    background: transparent; border: 1px solid #3f7d5a; color: #fff !important;
    border-radius: 12px; justify-content: flex-start; text-align: left;
}}
[data-testid="stSidebar"] .stButton > button:hover {{background: #0d6b3a; border-color: #fff;}}
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {{
    background: {MID}; border-color: {MID};
}}
.brand {{font-size: 1.2rem; font-weight: 700; margin-bottom: 2px;}}
.brand-sub {{font-size: .72rem; color: #9fc4ae !important; margin-bottom: 14px; letter-spacing: .08em;}}
.side-label {{font-size: .7rem; letter-spacing: .1em; text-transform: uppercase;
    color: #9fc4ae !important; margin: 14px 0 6px 0;}}

.footer {{text-align: center; color: #5a6c61; font-size: .8rem; margin-top: 36px;
    border-top: 1px solid #dbe5de; padding-top: 14px; line-height: 1.6;}}
</style>
""",
    unsafe_allow_html=True,
)

CREST = f"""
<svg class="crest" width="54" height="54" viewBox="0 0 54 54" xmlns="http://www.w3.org/2000/svg">
  <path d="M27 3 L48 11 V27 C48 40 38 48 27 51 C16 48 6 40 6 27 V11 Z" fill="{GREEN}"/>
  <path d="M27 8 L43 14 V27 C43 37 35 43 27 46 C19 43 11 37 11 27 V14 Z" fill="none" stroke="#fff" stroke-width="1.5"/>
  <path d="M19 28 L25 34 L36 21" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

SAMPLES = [
    "Motorcycle licence fee kitni hai?",
    "Licence banwane ke liye kitni umar chahiye",
    "How long is a learner permit valid?",
    "How can I check if a licence is real?",
]
NEW_TITLE = "New conversation"


# ---------- State ----------
def init_state():
    if "convs" not in st.session_state:
        st.session_state.convs = {1: {"title": NEW_TITLE, "messages": []}}
        st.session_state.current = 1
        st.session_state.next_id = 2
    st.session_state.setdefault("page", "Assistant")


def current_conv():
    return st.session_state.convs[st.session_state.current]


def new_conversation():
    cid = st.session_state.next_id
    st.session_state.next_id += 1
    st.session_state.convs[cid] = {"title": NEW_TITLE, "messages": []}
    st.session_state.current = cid
    st.session_state.page = "Assistant"


def open_conversation(cid):
    st.session_state.current = cid
    st.session_state.page = "Assistant"


def delete_conversation():
    cid = st.session_state.current
    st.session_state.convs.pop(cid, None)
    if not st.session_state.convs:
        st.session_state.convs = {1: {"title": NEW_TITLE, "messages": []}}
        st.session_state.next_id = 2
    st.session_state.current = max(st.session_state.convs)


# ---------- Data ----------
@st.cache_resource
def get_retriever():
    df, _ = load_kb()
    return Retriever(df)


def esc(text):
    return html.escape(safe_text(str(text))).replace("\n", "<br>")


def answer_query(raw):
    q, error = sanitize_query(raw)
    if error:
        return {"kind": "warn", "text": error}
    if is_injection(q):
        return {"kind": "blocked",
                "text": "This request tries to change the assistant's rules and cannot be processed. "
                        "Only Punjab driving licence questions are answered."}
    q = mask_pii(q)
    if is_out_of_scope(q):
        return {"kind": "refused", "text": REFUSAL_MESSAGE}
    out = build_answer(get_retriever().search(q))
    if out["status"] == "refused":
        return {"kind": "refused", "text": REFUSAL_MESSAGE}
    best = out["evidence"][0]
    if is_suspicious_passage(best["text"]):
        return {"kind": "blocked",
                "text": "The closest record was flagged as unsafe or unreliable and is not displayed. "
                        + REFUSAL_MESSAGE}
    return {"kind": "ok", "best": best, "evidence": out["evidence"]}


def render_reply(m):
    kind = m["kind"]
    if kind == "warn":
        st.warning(m["text"])
    elif kind == "blocked":
        st.markdown(f'<div class="blocked"><div class="label">Request blocked</div>{esc(m["text"])}</div>',
                    unsafe_allow_html=True)
    elif kind == "refused":
        st.markdown(f'<div class="notice"><div class="label">Information not available</div>'
                    f'{esc(m["text"])}</div>', unsafe_allow_html=True)
    else:
        b = m["best"]
        link = ""
        if b["source_url"]:
            u = html.escape(b["source_url"], quote=True)
            link = f' &nbsp;|&nbsp; <a href="{u}" target="_blank" rel="noopener noreferrer">{u}</a>'
        st.markdown(
            f'<div class="card"><div class="label">Official information</div>{esc(b["text"])}'
            f'<div class="src"><span class="chip">{esc(b["id"])}</span>{esc(b["title"])}'
            f' &nbsp;|&nbsp; Last updated: {esc(b["last_updated"] or "unknown")}{link}</div></div>',
            unsafe_allow_html=True,
        )
        with st.expander(f"Supporting records ({len(m['evidence'])})"):
            for e in m["evidence"]:
                st.markdown(f"**{e['id']}** &nbsp; {e['title']}")
                st.progress(min(max(e["score"], 0.0), 1.0), text=f"Relevance {e['score']:.2f}")
                if is_suspicious_passage(e["text"]):
                    st.warning("Flagged: contains instructions or code. Text hidden.")
                else:
                    st.text(safe_text(e["text"]))
                if e["source_url"]:
                    st.caption(e["source_url"])
                st.divider()


def page_header(title, subtitle):
    st.markdown(
        f'<div class="header">{CREST}<div><div class="title">{html.escape(title)}</div>'
        f'<div class="subtitle">{html.escape(subtitle)}</div></div></div>',
        unsafe_allow_html=True,
    )


# ---------- Pages ----------
def chat_page():
    page_header("Licence Sahulat", "Punjab Driving Licence Guide  |  English, Urdu and Roman Urdu")

    n = len(get_retriever().df)
    st.markdown(
        f'<div class="tiles">'
        f'<div class="tile"><div class="k">Records</div><div class="v">{n} official passages</div></div>'
        f'<div class="tile"><div class="k">Languages</div><div class="v">English | Urdu | Roman Urdu</div></div>'
        f'<div class="tile"><div class="k">Verification</div><div class="v">Source on every answer</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    conv = current_conv()
    pending = None
    if not conv["messages"]:
        st.markdown('<div class="section">Common questions</div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, s in enumerate(SAMPLES):
            if cols[i % 2].button(s, use_container_width=True, key=f"sample{i}"):
                pending = s

    prompt = st.chat_input("Type your question about fees, age, tests, documents or renewal", max_chars=500)
    prompt = prompt or pending

    if prompt:
        if conv["title"] == NEW_TITLE:
            t = mask_pii(safe_text(prompt)).strip()
            conv["title"] = (t[:30] + "...") if len(t) > 30 else t
        conv["messages"].append({"role": "user", "text": prompt})
        conv["messages"].append({"role": "assistant", "reply": answer_query(prompt)})

    if conv["messages"]:
        st.markdown('<div class="section">Conversation</div>', unsafe_allow_html=True)
    for m in conv["messages"]:
        if m["role"] == "user":
            with st.chat_message("user"):
                st.text(mask_pii(safe_text(m["text"])))
        else:
            with st.chat_message("assistant"):
                render_reply(m["reply"])

    st.markdown(
        '<div class="footer">Answers are drawn only from the knowledge base and always show their source.<br>'
        'Please confirm important details at dlims.punjab.gov.pk or your nearest licence centre.</div>',
        unsafe_allow_html=True,
    )


def get_admin_password():
    pw = os.environ.get("ADMIN_PASSWORD")
    if pw:
        return pw
    try:
        return st.secrets["ADMIN_PASSWORD"]
    except Exception:
        return None


def admin_page():
    page_header("Administration", "Manage knowledge base records")
    password = get_admin_password()
    if not password:
        st.error("Administration is disabled because no ADMIN_PASSWORD is configured.")
        return

    if not st.session_state.get("admin_ok"):
        st.markdown('<div class="section">Authorised access only</div>', unsafe_allow_html=True)
        entered = st.text_input("Password", type="password")
        if st.button("Sign in", type="primary"):
            if hmac.compare_digest(entered.encode(), password.encode()):
                st.session_state.admin_ok = True
                st.rerun()
            else:
                st.error("Incorrect password.")
        return

    c1, c2 = st.columns([4, 1])
    c1.markdown('<div class="section">Knowledge base records</div>', unsafe_allow_html=True)
    if c2.button("Sign out", use_container_width=True):
        st.session_state.admin_ok = False
        st.rerun()

    raw = pd.read_csv(KB_PATH, encoding="utf-8", dtype=str).fillna("")
    st.caption(f"{len(raw)} records in {os.path.basename(str(KB_PATH))}. Add rows at the bottom of the table.")
    edited = st.data_editor(raw, num_rows="dynamic", use_container_width=True, height=440)

    if st.button("Save changes", type="primary"):
        edited = edited.fillna("").astype(str)
        missing = [c for c in REQUIRED_COLUMNS if c not in edited.columns]
        ids = edited["id"].str.strip()
        if missing:
            st.error(f"Missing columns: {missing}")
        elif (ids == "").any() or (edited["text"].str.strip() == "").any():
            st.error("Every record needs an id and text.")
        elif ids.duplicated().any():
            st.error(f"Duplicate ids: {ids[ids.duplicated()].tolist()}")
        else:
            edited.to_csv(KB_PATH, index=False, encoding="utf-8")
            get_retriever.clear()
            st.success("Saved. The assistant now uses the updated records.")


# ---------- Run ----------
init_state()

# Main page first, so a new conversation title shows in the sidebar on the same run
if st.session_state.page == "Assistant":
    chat_page()
else:
    admin_page()

with st.sidebar:
    st.markdown('<div class="brand">Licence Sahulat</div>'
                '<div class="brand-sub">DRIVING LICENCE GUIDE</div>', unsafe_allow_html=True)
    st.radio("Navigation", ["Assistant", "Administration"], key="page",
             label_visibility="collapsed")
    st.divider()
    st.button("New conversation", use_container_width=True, on_click=new_conversation, key="new_conv")
    st.markdown('<div class="side-label">Recent conversations</div>', unsafe_allow_html=True)
    for cid in sorted(st.session_state.convs, reverse=True):
        c = st.session_state.convs[cid]
        st.button(
            c["title"], key=f"conv{cid}", use_container_width=True,
            type="primary" if cid == st.session_state.current else "secondary",
            on_click=open_conversation, args=(cid,),
        )
    st.divider()
    st.button("Delete this conversation", use_container_width=True,
              on_click=delete_conversation, key="del_conv")
    st.caption("Punjab Driving Licence Information Service")