import html
import os

import streamlit as st
from dotenv import load_dotenv

from models.chat_message import ChatMessage
from services.chat_service import ChatService

load_dotenv()


@st.cache_resource
def get_chat_service(api_key: str, model_name: str) -> ChatService:
    return ChatService(api_key=api_key, model_name=model_name)

st.set_page_config(
    page_title="Aura — AI companion",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

    :root {
        --ink: #f5f4fb;
        --muted: #9694a8;
        --surface: rgba(255, 255, 255, .055);
        --line: rgba(255, 255, 255, .085);
        --violet: #a78bfa;
        --mint: #78e7c2;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }
    .stApp {
        color: var(--ink);
        background:
            radial-gradient(ellipse at 68% 12%, rgba(108, 76, 182, .17), transparent 35%),
            radial-gradient(ellipse at 34% 72%, rgba(51, 125, 114, .08), transparent 36%),
            #0d0d13;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stToolbar"] { right: 1.5rem; }
    [data-testid="stMain"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1160px;
        padding: 2rem 3.4rem 7rem;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #12121a 0%, #101017 100%);
        border-right: 1px solid rgba(255,255,255,.065);
    }
    [data-testid="stSidebar"] > div:first-child { padding: 1.25rem 1rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: var(--muted);
        font-size: .82rem;
    }
    .brand {
        display: flex;
        align-items: center;
        gap: 11px;
        margin: 0 0 2rem 3px;
        color: #f8f6ff;
        font: 800 1.25rem 'Manrope', sans-serif;
        letter-spacing: -.055em;
    }
    .brand-mark {
        display: grid;
        width: 35px;
        height: 35px;
        place-items: center;
        border: 1px solid rgba(255,255,255,.3);
        border-radius: 12px;
        background: linear-gradient(145deg, #c8b5ff, #8261df 58%, #514099);
        box-shadow: 0 5px 22px rgba(145, 110, 231, .36), inset 0 1px rgba(255,255,255,.65);
        color: white;
        font-size: 1.1rem;
    }
    .sidebar-label {
        margin: 1.8rem 0 .65rem 4px;
        color: #737183;
        font-size: .67rem;
        font-weight: 700;
        letter-spacing: .15em;
        text-transform: uppercase;
    }
    [data-testid="stSidebar"] .stButton > button {
        min-height: 2.7rem;
        border: 1px solid var(--line);
        border-radius: 11px;
        background: rgba(255,255,255,.045);
        color: #e9e7f2;
        text-align: left;
        transition: .2s ease;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        border-color: rgba(167,139,250,.48);
        background: rgba(167,139,250,.09);
        color: white;
    }
    .history-item {
        overflow: hidden;
        padding: .55rem .25rem;
        color: #aaa8b8;
        font-size: .82rem;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .profile-card {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-top: 2rem;
        padding: .8rem;
        border: 1px solid var(--line);
        border-radius: 14px;
        background: rgba(255,255,255,.035);
    }
    .profile-avatar {
        display: grid;
        width: 32px;
        height: 32px;
        place-items: center;
        border-radius: 11px;
        background: linear-gradient(135deg, #8b75c7, #514c78);
        color: #fff;
        font-size: .8rem;
        font-weight: 700;
    }
    .profile-copy { color: #eee; font-size: .78rem; font-weight: 600; }
    .profile-copy span { display: block; margin-top: 2px; color: #858294; font-size: .68rem; font-weight: 400; }

    .topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin: .25rem 0 5rem;
    }
    .topbar-title { color: #aaa8b9; font-size: .87rem; }
    .topbar-status {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: .48rem .78rem;
        border: 1px solid rgba(120,231,194,.17);
        border-radius: 999px;
        background: rgba(120,231,194,.055);
        color: #b7ead9;
        font-size: .72rem;
    }
    .status-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: var(--mint);
        box-shadow: 0 0 10px rgba(120,231,194,.85);
    }
    .welcome {
        max-width: 770px;
        margin: 0 auto 2.2rem;
        text-align: center;
    }
    .orb-wrap {
        display: grid;
        width: 102px;
        height: 102px;
        place-items: center;
        margin: 0 auto 1.8rem;
        border: 1px solid rgba(255,255,255,.18);
        border-radius: 34px;
        background:
            radial-gradient(circle at 32% 22%, rgba(255,255,255,.92), transparent 14%),
            radial-gradient(circle at 35% 27%, #dbcaff 0%, #a88cf4 27%, #7956cf 57%, #42376a 100%);
        box-shadow: 0 0 70px rgba(142,110,220,.25), inset 0 2px 3px rgba(255,255,255,.58), inset 0 -12px 25px rgba(34,22,68,.4);
        color: white;
        font-size: 2.3rem;
        text-shadow: 0 2px 16px rgba(255,255,255,.8);
    }
    .eyebrow {
        margin-bottom: .85rem;
        color: #b9a2ff;
        font-size: .72rem;
        font-weight: 700;
        letter-spacing: .18em;
        text-transform: uppercase;
    }
    .welcome h1 {
        margin: 0;
        color: #f6f4fb;
        font: 700 clamp(2.2rem, 5vw, 3.45rem)/1.14 'Manrope', sans-serif;
        letter-spacing: -.065em;
    }
    .welcome h1 span {
        background: linear-gradient(100deg, #d0c0ff 8%, #a78bfa 48%, #84ddc4 100%);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }
    .welcome-copy {
        margin: 1rem auto 0;
        color: #a5a3b2;
        font-size: .98rem;
        line-height: 1.7;
    }
    .prompt-label {
        margin: 2.35rem 0 .8rem;
        color: #8d8a9d;
        font-size: .73rem;
        font-weight: 600;
        letter-spacing: .04em;
    }
    [data-testid="stHorizontalBlock"] [data-testid="stButton"] > button {
        min-height: 5.3rem;
        padding: .85rem 1rem;
        border: 1px solid rgba(255,255,255,.085);
        border-radius: 16px;
        background: linear-gradient(145deg, rgba(255,255,255,.075), rgba(255,255,255,.025));
        box-shadow: inset 0 1px rgba(255,255,255,.07), 0 12px 28px rgba(0,0,0,.12);
        color: #d7d4e2;
        font-size: .82rem;
        line-height: 1.45;
        text-align: left;
        transition: .22s ease;
    }
    [data-testid="stHorizontalBlock"] [data-testid="stButton"] > button:hover {
        transform: translateY(-2px);
        border-color: rgba(167,139,250,.38);
        background: linear-gradient(145deg, rgba(167,139,250,.15), rgba(255,255,255,.04));
        color: white;
    }
    [data-testid="stHorizontalBlock"] [data-testid="stButton"] > button [data-testid="stMarkdownContainer"] p {
        display: block;
        margin: 0;
        white-space: normal;
    }
    [data-testid="stHorizontalBlock"] [data-testid="stButton"] > button:focus:not(:active) {
        border-color: rgba(167,139,250,.55);
        color: white;
    }
    [data-testid="stChatMessage"] {
        gap: 1rem;
        padding: 1.2rem 1.35rem;
        border: 1px solid rgba(255,255,255,.065);
        border-radius: 19px;
        background: rgba(255,255,255,.027);
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: rgba(167,139,250,.075);
        border-color: rgba(167,139,250,.12);
    }
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {
        color: #e5e2ed;
        font-size: .92rem;
        line-height: 1.75;
    }
    [data-testid="stChatInput"] {
        max-width: 860px;
        margin: 0 auto;
        border: 1px solid rgba(255,255,255,.14);
        border-radius: 19px;
        background: linear-gradient(145deg, rgba(37,36,49,.97), rgba(24,23,32,.97));
        box-shadow: 0 18px 55px rgba(0,0,0,.38), inset 0 1px rgba(255,255,255,.09);
    }
    [data-testid="stChatInput"] > div:first-child {
        border-radius: 18px;
        background: linear-gradient(145deg, rgba(37,36,49,.97), rgba(24,23,32,.97));
    }
    [data-testid="stBottom"] > div {
        background: linear-gradient(180deg, rgba(13,13,19,.72), #0d0d13) !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #f1eff8;
        font-size: .91rem;
    }
    [data-testid="stChatInput"] textarea::placeholder { color: #868394; }
    [data-testid="stChatInput"] button {
        border-radius: 11px;
        background: linear-gradient(145deg, #bba8ff, #8463df);
        box-shadow: inset 0 1px rgba(255,255,255,.45), 0 3px 13px rgba(131,99,223,.3);
        color: white;
    }
    .footer-note {
        margin: .8rem auto 0;
        color: #777586;
        font-size: .68rem;
        text-align: center;
    }
    .stSpinner > div { border-top-color: var(--violet) !important; }
    @media (max-width: 720px) {
        [data-testid="stMainBlockContainer"] { padding: 1.1rem 1rem 6rem; }
        .topbar { margin: .3rem 0 3.2rem; }
        .welcome { margin-bottom: 1.4rem; }
        .orb-wrap { width: 78px; height: 78px; border-radius: 27px; font-size: 1.8rem; }
        .welcome-copy { font-size: .88rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = []
messages: list[ChatMessage] = st.session_state.messages

with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-mark">✦</div> aura</div>',
        unsafe_allow_html=True,
    )
    if st.button("＋   New conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown('<div class="sidebar-label">Your space</div>', unsafe_allow_html=True)
    if messages:
        first_user_message = next(
            (message.content for message in messages if message.role == "user"),
            "New conversation",
        )
        history_label = html.escape(first_user_message[:34])
        st.markdown(
            f'<div class="history-item">◉ &nbsp; {history_label}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<div class="history-item">Your conversations will appear here</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-label">About Aura</div>', unsafe_allow_html=True)
    st.markdown("A thoughtful space to explore ideas, solve problems, and get things done.")
    st.markdown(
        """
        <div class="profile-card">
            <div class="profile-avatar">A</div>
            <div class="profile-copy">Aura AI<span>Here whenever you need</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <div class="topbar">
        <div class="topbar-title">A little space for big ideas</div>
        <div class="topbar-status"><span class="status-dot"></span> Ready to help</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not messages:
    st.markdown(
        """
        <div class="welcome">
            <div class="orb-wrap">✦</div>
            <div class="eyebrow">Your AI companion</div>
            <h1>Curiosity looks good<br>on <span>you.</span></h1>
            <div class="welcome-copy">
                A fresh perspective is just a message away.<br>
                What would you like to explore today?
            </div>
            <div class="prompt-label">A few places we could start</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    prompts = [
        ("✧  Learn something", "Explain a complex idea in a simple, memorable way"),
        ("↗  Make a plan", "Help me turn a big goal into small, doable steps"),
        ("⌘  Get creative", "Give me a fresh idea for a project I'm working on"),
    ]
    prompt_columns = st.columns(3)
    for column, (label, prompt) in zip(prompt_columns, prompts):
        with column:
            if st.button(f"{label}\n\n{prompt}", key=f"suggestion-{label}", use_container_width=True):
                st.session_state.pending_prompt = prompt
else:
    for message in messages:
        with st.chat_message(message.role):
            st.markdown(message.content)

pending_prompt = st.session_state.pop("pending_prompt", None)
user_prompt = st.chat_input("Ask anything — big thoughts, small questions…") or pending_prompt

if user_prompt:
    user_message = ChatMessage(role="user", content=user_prompt)
    messages.append(user_message)
    with st.chat_message("user"):
        st.markdown(user_message.content)

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        st.error("GROQ_API_KEY is missing. Add it to your .env file to start chatting.")
        st.stop()

    model_name = os.getenv("MODEL", "llama-3.3-70b-versatile")
    chat = get_chat_service(api_key, model_name)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response = chat.respond(messages)
        st.markdown(response.content)
    messages.append(response)
    st.rerun()

st.markdown('<div class="footer-note">Aura can make mistakes. Trust your judgment on important things.</div>', unsafe_allow_html=True)
