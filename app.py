import os, sys, tempfile, hashlib
from pathlib import Path

ROOT = Path("/content/NEXORE_AI")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import streamlit as st
from src.orchestrator import SupportOrchestrator

st.set_page_config(
    page_title="NEXORE AI",
    page_icon="✳",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ---------- VISUAL SYSTEM ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');

.stApp {
 background:#11110f;
 color:#eeeae1;
 font-family:'DM Sans',sans-serif;
}
header[data-testid="stHeader"] {background:#11110f;}
[data-testid="stSidebar"] {display:none!important;}
.block-container {max-width:1120px;padding:2rem 2rem 4rem;}
h1,h2,h3 {font-family:'Space Grotesk',sans-serif;color:#f4efe5;}
.brand {text-align:center;padding:34px 0 26px;}
.brand-name {font-family:'Space Grotesk';font-size:46px;font-weight:700;letter-spacing:5px;}
.brand-mark {color:#d99a55;}
.brand-sub {font-size:11px;letter-spacing:4px;color:#9b9589;margin-top:9px;}
.section-label {font-size:11px;letter-spacing:3px;color:#d99a55;font-weight:700;margin:26px 0 14px;}
.metric {background:#1b1b18;border:1px solid #35342d;border-radius:14px;padding:18px;min-height:100px;}
.metric-label {font-size:10px;letter-spacing:1.5px;color:#a49d90;}
.metric-value {font-family:'Space Grotesk';font-size:25px;font-weight:700;margin-top:9px;color:#f3e8d6;}
.metric-note {font-size:11px;color:#a49d90;margin-top:4px;}
.panel {background:#1b1b18;border:1px solid #35342d;border-radius:16px;padding:20px;margin-bottom:16px;}
.step {background:#20201b;border:1px solid #39372e;border-radius:12px;padding:15px;}
.step-no {font-size:11px;color:#d99a55;}
.step-title {font-weight:700;font-size:13px;margin-top:7px;}
.step-desc {font-size:11px;color:#a49d90;margin-top:5px;}
.status {color:#91c69c;}
.muted {color:#a49d90;}
.stButton>button {background:#bd8045;color:#17130f;border:0;border-radius:9px;font-weight:700;}
.stButton>button:hover {background:#dfa968;color:#17130f;}
.stChatMessage {background:#20201b;border:1px solid #39372e;border-radius:13px;}
.stChatInput textarea {background:#20201b!important;color:#f4efe5!important;}
div[data-testid="stAudio"] {width:100%;}
hr {border-color:#35342d;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# ---------- AGENT ----------
@st.cache_resource
def load_agent():
    return SupportOrchestrator()

if "nexore_agent" not in st.session_state:
    st.session_state.nexore_agent = load_agent()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "trace" not in st.session_state:
    st.session_state.trace = {}
if "last_audio_hash" not in st.session_state:
    st.session_state.last_audio_hash = ""

agent = st.session_state.nexore_agent

def handle_message(message):
    message = message.strip()
    if not message:
        return

    st.session_state.messages.append(
        {"role": "user", "content": message}
    )

    try:
        answer = agent.respond(message)
        if not isinstance(answer, str):
            answer = str(answer)
    except Exception as exc:
        answer = f"Request failed: {exc}"

    st.session_state.messages.append(
        {"role": "assistant", "content": answer}
    )

    try:
        st.session_state.trace = agent.get_last_trace()
    except Exception:
        st.session_state.trace = {}

def voice_transcribe(audio_bytes):
    from src.voice import transcribe_audio

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(audio_bytes)
        audio_path = f.name

    try:
        result = transcribe_audio(audio_path)
        if isinstance(result, tuple):
            return result[0]
        if isinstance(result, dict):
            return result.get("text", "")
        return str(result)
    finally:
        Path(audio_path).unlink(missing_ok=True)

def voice_speak(message):
    from src.voice import synthesize_speech

    audio_dir = ROOT / "outputs" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    output = audio_dir / "nexore_response.wav"

    result = synthesize_speech(message, str(output))

    if output.exists():
        return output
    if isinstance(result, str) and Path(result).exists():
        return Path(result)
    return None

# ---------- HEADER ----------
st.markdown("""
<div class="brand">
 <div class="brand-name">NEXORE <span class="brand-mark">✳</span></div>
 <div class="brand-sub">AUTONOMOUS CUSTOMER INTELLIGENCE</div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# ---------- REAL PROJECT STATUS ----------
dataset = ROOT / "dataset" / "Capstone_Project_Dataset_FTTT_2026"
kb_path = dataset / "kb"
data_path = dataset / "data"

voice_ready = (
    (ROOT / "src" / "voice.py").exists()
    and (ROOT / "src" / "kokoro_tts_worker.py").exists()
)
rag_ready = kb_path.exists()
data_ready = data_path.exists()

st.markdown('<div class="section-label">SYSTEM SNAPSHOT</div>',
            unsafe_allow_html=True)

cols = st.columns(4)
cards = [
    ("AGENT CORE", "ONLINE", "Orchestrator loaded"),
    ("KNOWLEDGE BASE", "READY" if rag_ready else "CHECK", "Dataset availability"),
    ("CUSTOMER DATA", "READY" if data_ready else "CHECK", "Dataset availability"),
    ("VOICE ENGINE", "READY" if voice_ready else "CHECK", "Whisper + Kokoro files")
]

for col, (label, value, note) in zip(cols, cards):
    with col:
        st.markdown(f"""
        <div class="metric">
          <div class="metric-label">{label}</div>
          <div class="metric-value">{value}</div>
          <div class="metric-note">{note}</div>
        </div>
        """, unsafe_allow_html=True)

# ---------- EXECUTION FLOW ----------
st.markdown('<div class="section-label">AGENT EXECUTION FLOW</div>',
            unsafe_allow_html=True)

steps = st.columns(4)
for col, number, title, desc in zip(
    steps,
    ["01", "02", "03", "04"],
    ["UNDERSTAND", "RETRIEVE", "EXECUTE", "VALIDATE"],
    ["Identify customer intent", "Find relevant information",
     "Run the support workflow", "Validate and record response"]
):
    with col:
        st.markdown(f"""
        <div class="step">
          <div class="step-no">{number}</div>
          <div class="step-title">{title}</div>
          <div class="step-desc">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

# ---------- MAIN WORKSPACE ----------
st.markdown('<div class="section-label">CONVERSATION WORKSPACE</div>',
            unsafe_allow_html=True)

chat_col, intelligence_col = st.columns([1.65, 1], gap="large")

with chat_col:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("### ✳ NEXORE Assistant")
    st.caption("ZentroMart · Customer support intelligence")

    chat_box = st.container(height=390)

    with chat_box:
        if not st.session_state.messages:
            st.markdown("""
            **Welcome to NEXORE.**

            I can assist with:
            - Order tracking and verification
            - Product discovery
            - Returns and refund policies
            - Damaged-item complaints
            - Support tickets and human handover

            Start a conversation below.
            """)

        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    prompt = st.chat_input("Message NEXORE...")

    if prompt:
        handle_message(prompt)
        st.rerun()

    st.divider()
    st.markdown("**VOICE ASSISTANT**")
    st.caption("Record a message. NEXORE will transcribe it, respond and generate speech.")

    try:
        audio_input = st.audio_input("Record your message", key="nexore_audio")

        if audio_input is not None:
            audio_bytes = audio_input.getvalue()
            audio_hash = hashlib.sha256(audio_bytes).hexdigest()

            if audio_hash != st.session_state.last_audio_hash:
                st.session_state.last_audio_hash = audio_hash

                with st.spinner("Transcribing voice..."):
                    transcript = voice_transcribe(audio_bytes)

                if transcript.strip():
                    st.info("Recognized: " + transcript)
                    handle_message(transcript)

                    reply = st.session_state.messages[-1]["content"]

                    with st.spinner("Generating spoken response..."):
                        audio_file = voice_speak(reply)

                    if audio_file:
                        st.audio(str(audio_file))
                    else:
                        st.warning("Text response completed, but speech generation returned no audio.")

                    st.rerun()

    except Exception as exc:
        st.warning(f"Voice service unavailable: {exc}")

    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.trace = {}
        st.session_state.last_audio_hash = None

        # Reset microphone widget
        st.session_state.pop("nexore_audio", None)

        try:
            agent.reset()
        except Exception:
            pass

        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

# ---------- EXECUTION INTELLIGENCE ----------
with intelligence_col:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("### Execution intelligence")

    trace = st.session_state.trace

    if trace:
        st.markdown("**Latest intent**")
        st.code(str(trace.get("intent", "Unknown")))

        st.markdown("**Response validation**")
        if trace.get("response_valid"):
            st.markdown('<span class="status">● Valid response</span>',
                        unsafe_allow_html=True)
        else:
            st.warning("Response validation pending")

        st.markdown("**Order verification**")
        st.write(
            "Verified" if trace.get("agent_verified")
            else "Not required or pending"
        )

        if trace.get("timestamp"):
            st.caption(trace["timestamp"])
    else:
        st.caption("Your execution trace will appear after your first request.")

    st.divider()
    st.markdown("### Operational safeguards")
    st.markdown("""
    <p class="status">● Order verification workflow</p>
    <p class="status">● Human escalation support</p>
    <p class="status">● No automatic refund approval</p>
    <p class="status">● Audit event recording</p>
    """, unsafe_allow_html=True)

    st.divider()
    st.markdown("### Project resources")
    st.caption("Dataset: Capstone FTTT 2026")
    st.caption("Agent: SupportOrchestrator")
    st.caption("Speech: Faster-Whisper + Kokoro")
    st.markdown('</div>', unsafe_allow_html=True)

# ---------- FOOTER ----------
st.markdown("---")
st.markdown(
    "<center><small>NEXORE AI · CUSTOMER INTELLIGENCE PLATFORM · "
    "VOICE + RAG + AGENT ORCHESTRATION</small></center>",
    unsafe_allow_html=True
)
