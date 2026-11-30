from pathlib import Path
import streamlit as st
from src.agent import SupportAgent
from src.voice import transcribe_audio, synthesize_speech
from streamlit_mic_recorder import mic_recorder

st.set_page_config(
    page_title="VoiceOps AI | ZentroMart",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #080d1a;
    --panel: #111a2e;
    --line: #24314b;
    --blue: #62a5ff;
    --violet: #a78bfa;
    --muted: #9aa9c4;
}
.stApp {
    background: radial-gradient(ellipse at 70% 0%, #18264b 0%, #0b1223 43%, #080d1a 100%);
    color: #edf3ff;
    font-family: 'Inter', sans-serif;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101a30, #0a1020);
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] * { color: #e7edff; }
.block-container { padding-top: 2rem; padding-bottom: 2rem; max-width: 1500px; }
h1, h2, h3 { letter-spacing: -0.7px; }
.hero {
    padding: 30px 32px;
    border: 1px solid #34456b;
    border-radius: 24px;
    background: linear-gradient(115deg, #17284b 0%, #20234c 55%, #30204e 100%);
    box-shadow: 0 15px 45px #00000030;
    margin-bottom: 24px;
}
.eyebrow {
    text-transform: uppercase; letter-spacing: 2px;
    font-size: 11px; font-weight: 800; color: #9ec8ff;
}
.hero h1 { font-size: 36px; font-weight: 800; margin: 10px 0 8px; color: #fff; }
.hero p { color: #c0cde7; font-size: 14px; margin: 0; line-height: 1.7; }
.pill {
    display: inline-block; padding: 7px 11px; border-radius: 30px;
    background: #ffffff12; border: 1px solid #ffffff24;
    color: #dce8ff; font-size: 11px; margin: 15px 6px 0 0;
}
.section-label {
    color: #a8b9d8; font-size: 11px; font-weight: 800;
    letter-spacing: 1.8px; text-transform: uppercase; margin: 12px 0 15px;
}
.metric-card {
    background: linear-gradient(145deg, #141f36, #10182a);
    border: 1px solid #293954; border-radius: 18px;
    padding: 20px; min-height: 128px;
}
.metric-label { color: #a6b5d0; font-size: 12px; font-weight: 600; }
.metric-value { color: #f3f6ff; font-size: 29px; font-weight: 800; margin: 9px 0 4px; }
.metric-note { color: #83b7ff; font-size: 11px; }
.panel {
    background: #10192a; border: 1px solid #293750;
    border-radius: 20px; padding: 22px; margin-bottom: 18px;
}
.panel-title { color: #f0f4ff; font-size: 17px; font-weight: 700; margin-bottom: 5px; }
.panel-sub { color: #95a5c2; font-size: 12px; margin-bottom: 20px; }
.status-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 13px 0; border-bottom: 1px solid #26334a; font-size: 13px;
}
.status-row:last-child { border-bottom: none; }
.status-ok { color: #65e6b2; font-size: 11px; font-weight: 700; }
.status-warn { color: #ffce78; font-size: 11px; font-weight: 700; }
.tip {
    background: #192641; border: 1px solid #34476b; border-radius: 13px;
    padding: 13px 15px; color: #c8d8f4; font-size: 12px; margin-top: 10px;
}
div[data-testid="stChatMessage"] {
    background: #111b2d; border: 1px solid #293750;
    border-radius: 16px; padding: 14px 16px; margin-bottom: 12px;
}
.stChatInput textarea {
    background: #111a2d !important; color: #fff !important;
}
.stButton button {
    border-radius: 10px; border: 1px solid #3d5d92;
    background: linear-gradient(100deg, #245baf, #6245ad);
    color: white; font-weight: 700; padding: 10px 14px;
}
.stButton button:hover { border-color: #93bcff; color: white; }
[data-testid="stMetric"] {
    background: #131e32; border: 1px solid #2b3b56;
    padding: 17px; border-radius: 15px;
}
[data-testid="stMetricLabel"] { color: #a8b9d4; }
[data-testid="stMetricValue"] { color: #f5f7ff; }
hr { border-color: #293750; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

if "agent" not in st.session_state:
    st.session_state.agent = SupportAgent()
if "messages" not in st.session_state:
    st.session_state.messages = []

agent = st.session_state.agent

with st.sidebar:
    st.markdown("""
    <div style="padding:12px 0 24px">
      <div style="font-size:11px;letter-spacing:2px;color:#91baff;font-weight:800">VOICEOPS PLATFORM</div>
      <div style="font-size:25px;font-weight:800;margin-top:8px">◈ VoiceOps <span style="color:#a78bfa">AI</span></div>
      <div style="font-size:12px;color:#94a7c7;margin-top:5px">Customer Intelligence Suite</div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()
    st.markdown("#### WORKSPACE")
    st.markdown("◉ &nbsp; Support Console")
    st.markdown("⌘ &nbsp; Knowledge Retrieval")
    st.markdown("◎ &nbsp; Order Verification")
    st.markdown("◇ &nbsp; Ticket Operations")
    st.divider()
    st.markdown("#### SYSTEM HEALTH")
    st.markdown('<div class="status-row"><span>Knowledge base</span><span class="status-ok">● READY</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="status-row"><span>Order tools</span><span class="status-ok">● READY</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="status-row"><span>Local voice</span><span class="status-ok">● READY</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="tip">🔒 Order details remain protected until verification succeeds.</div>', unsafe_allow_html=True)
    st.divider()
    if st.button("＋  New conversation", use_container_width=True):
        st.session_state.agent.reset()
        st.session_state.messages = []
        st.rerun()
    st.caption("VOICEOPS 2026 · DEMO ENVIRONMENT")

st.markdown("""
<div class="hero">
  <div class="eyebrow">✦ Intelligent customer support</div>
  <h1>Support, reimagined.</h1>
  <p>One intelligent workspace for customer questions, policy-grounded answers,<br>
  secure order verification and support-ticket workflows.</p>
  <span class="pill">✦ AI ASSISTANT</span>
  <span class="pill">◈ KNOWLEDGE-BASED</span>
  <span class="pill">⬡ SECURITY-FIRST</span>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="section-label">LIVE WORKSPACE OVERVIEW</div>', unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Knowledge sections", len(agent.retriever.documents), "Indexed")
m2.metric("Products indexed", len(agent.retriever.products), "Catalogue")
m3.metric("Messages exchanged", len(st.session_state.messages), "This session")
m4.metric("Verification", "Enabled", "Protected order access")

st.markdown("")
left, right = st.columns([1.65, 1], gap="large")

with left:
    st.markdown("""
    <div class="panel">
      <div class="panel-title">✦ Customer Support Console</div>
      <div class="panel-sub">Ask a question or continue a conversation with the ZentroMart assistant.</div>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.messages:
        st.markdown("""
        <div class="panel">
          <div style="font-size:35px;margin-bottom:12px">✧</div>
          <div class="panel-title">How can we help today?</div>
          <div class="panel-sub">Start with a question below. The assistant uses the supplied knowledge base and support tools.</div>
        </div>
        """, unsafe_allow_html=True)

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask about refunds, returns, delivery or an order…")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Reviewing your request…"):
                answer = agent.respond(prompt)
            st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

with right:
    st.markdown("""
    <div class="panel">
      <div class="panel-title">◈ Platform intelligence</div>
      <div class="panel-sub">Core modules available in this demo</div>
      <div class="status-row"><span>Knowledge retrieval</span><span class="status-ok">● ONLINE</span></div>
      <div class="status-row"><span>Policy responses</span><span class="status-ok">● ONLINE</span></div>
      <div class="status-row"><span>Verification flow</span><span class="status-ok">● ONLINE</span></div>
      <div class="status-row"><span>Ticket workflow</span><span class="status-ok">● CONNECTED</span></div>
      <div class="status-row"><span>Voice processing</span><span class="status-ok">● READY</span></div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="panel">
      <div class="panel-title">⚡ Try a quick prompt</div>
      <div class="panel-sub">Select an example to start a new message.</div>
    </div>
    """, unsafe_allow_html=True)

    examples = [
        "How long does a UPI refund take?",
        "What is the return policy for electronics?",
        "I need help with order 89782837",
        "My order arrived damaged. I want to raise a complaint.",
    ]
    for i, example in enumerate(examples):
        if st.button(example, key=f"example_{i}", use_container_width=True):
            st.session_state.pending_prompt = example
            st.rerun()

    if "pending_prompt" in st.session_state:
        chosen = st.session_state.pop("pending_prompt")
        st.session_state.messages.append({"role": "user", "content": chosen})
        answer = agent.respond(chosen)
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

st.markdown("<hr>", unsafe_allow_html=True)
st.markdown(
    "<div style='text-align:center;color:#7284a4;font-size:11px;padding:10px'>"
    "VOICEOPS AI · ZENTROMART CUSTOMER SUPPORT · SYNTHETIC DATASET · CAPSTONE 2026"
    "</div>",
    unsafe_allow_html=True,
)



st.markdown("---")



st.markdown("---")
st.header("🎙️ Voice Support")
st.caption("Speak to the support assistant. Your transcript and its reply appear side by side.")

voice_left, voice_right = st.columns([1, 1], gap="large")

with voice_left:
    st.subheader("Your voice")
    recording = mic_recorder(
        start_prompt="🎙️ Start recording",
        stop_prompt="⏹️ Stop recording",
        just_once=True,
        use_container_width=True,
        format="wav",
        key="voice_chat_recorder",
    )

    if recording and recording.get("bytes"):
        recording_id = recording.get("id") or str(len(recording["bytes"]))
        if st.session_state.get("processed_voice_id") != recording_id:
            st.session_state["voice_recording_bytes"] = recording["bytes"]
            st.session_state["pending_voice_id"] = recording_id

    audio_bytes = st.session_state.get("voice_recording_bytes")
    pending_id = st.session_state.get("pending_voice_id")

    if audio_bytes and pending_id:
        st.audio(audio_bytes, format="audio/wav")
        st.info("Recording ready. Processing your message…")

        if st.session_state.get("processed_voice_id") != pending_id:
            try:
                audio_dir = Path("outputs/audio")
                audio_dir.mkdir(parents=True, exist_ok=True)
                input_path = audio_dir / "voice_question.wav"
                input_path.write_bytes(audio_bytes)

                with st.spinner("Recognizing your speech…"):
                    transcript, _ = transcribe_audio(
                        input_path, language_code="en-IN"
                    )

                if not transcript.strip():
                    st.warning("I couldn't hear any words clearly. Please try again.")
                else:
                    st.session_state["voice_last_transcript"] = transcript
                    st.session_state.messages.append(
                        {"role": "user", "content": transcript}
                    )

                    with st.spinner("Preparing your answer…"):
                        answer = agent.respond(transcript)

                    st.session_state["voice_last_answer"] = answer
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )

                    reply_path = audio_dir / "voice_chat_reply.wav"
                    with st.spinner("Generating spoken reply…"):
                        synthesize_speech(
                            answer,
                            reply_path,
                            language_code="en-IN",
                            voice=None,
                        )

                    st.session_state["voice_chat_reply_path"] = str(reply_path)
                    st.session_state["processed_voice_id"] = pending_id
            except Exception as exc:
                st.error(f"Voice conversation failed: {exc}")
            finally:
                st.session_state.pop("voice_recording_bytes", None)
                st.session_state.pop("pending_voice_id", None)

with voice_right:
    st.subheader("Conversation")

    transcript = st.session_state.get("voice_last_transcript")
    answer = st.session_state.get("voice_last_answer")
    reply_path = st.session_state.get("voice_chat_reply_path")

    if transcript:
        st.markdown("**You said**")
        st.info(transcript)

    if answer:
        st.markdown("**VoiceOps reply**")
        st.markdown(answer)

    if reply_path and Path(reply_path).exists():
        st.markdown("**🔊 Listen to the reply**")
        st.audio(
            Path(reply_path).read_bytes(),
            format="audio/wav",
        )

