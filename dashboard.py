"""
MirrorMind Studio v2 — AI Interview Cockpit
A genuinely different interface: dark broadcast-studio aesthetic,
live webcam face tracking, searchable 52-question bank + unlimited
custom questions, real-time scoring meters.
"""
import streamlit as st
import pandas as pd
import numpy as np
import json, os, sys, time
import plotly.graph_objects as go

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

from questions.question_bank import (get_all_questions, QUESTION_BANK,
                                     search_questions, make_custom_question)
from answer_analyzer import full_analysis
from facial_analyzer  import generate_synthetic_session, MEDIAPIPE_AVAILABLE
from ab_experiment     import get_experiment_results, generate_feedback_message
from live_components   import (live_score_meter, studio_header, waveform_bars,
                               studio_pulse_badge)

st.set_page_config(page_title="MirrorMind Studio", page_icon="◈",
                   layout="wide", initial_sidebar_state="expanded")

# ── GLOBAL CSS — broadcast studio aesthetic ───────────────────────────────────
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
  [data-testid="stAppViewContainer"] { background: #0B0B11; }
  [data-testid="stHeader"] { background: transparent; }
  [data-testid="stSidebar"] { background: #0F0F16; border-right: 1px solid #1F1F2B; }
  [data-testid="stSidebar"] * { color: #C4C4D4 !important; font-family: 'Inter', sans-serif; }

  h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; color: #EDEDF2 !important; }
  p, span, div, label { color: #C4C4D4; }
  .stMarkdown p { color: #C4C4D4; }

  .studio-card { background: #14141C; border: 1px solid #232331; border-radius: 14px;
                 padding: 1.4rem 1.6rem; margin-bottom: 0.8rem; }
  .studio-card-glow { background: #14141C; border: 1px solid #8B5CF655; border-radius: 14px;
                 padding: 1.4rem 1.6rem; margin-bottom: 0.8rem;
                 box-shadow: 0 0 24px #8B5CF622; }
  .mono { font-family: 'JetBrains Mono', monospace; }
  .label-mono { font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 1.5px;
                color: #6B6B7D; text-transform: uppercase; }
  .accent-text { color: #A78BFA; }
  .value-big { font-family: 'Space Grotesk', sans-serif; font-size: 2.4rem; font-weight: 700;
               color: #EDEDF2; line-height: 1; }
  .tag-pill { display:inline-block; padding: 3px 10px; border-radius: 20px; font-size: 11px;
              font-weight: 600; margin: 2px; font-family: 'JetBrains Mono', monospace; }
  .pill-violet { background: #8B5CF622; color: #A78BFA; border: 1px solid #8B5CF655; }
  .pill-amber  { background: #F5A62322; color: #F5A623; border: 1px solid #F5A62355; }
  .pill-green  { background: #4ADE8022; color: #4ADE80; border: 1px solid #4ADE8055; }
  .pill-red    { background: #FF4D4D22; color: #FF8A8A; border: 1px solid #FF4D4D55; }

  .stButton button { background: #1A1A24 !important; color: #EDEDF2 !important;
                     border: 1px solid #2A2A38 !important; border-radius: 10px !important;
                     font-family: 'Inter', sans-serif !important; font-weight: 500 !important; }
  .stButton button:hover { border-color: #8B5CF6 !important; color: #A78BFA !important; }
  div[data-testid="stFormSubmitButton"] button,
  .stButton button[kind="primary"] {
     background: linear-gradient(135deg, #8B5CF6, #7C3AED) !important;
     color: white !important; border: none !important;
  }

  .stTextInput input, .stTextArea textarea {
     background: #14141C !important; color: #EDEDF2 !important;
     border: 1px solid #2A2A38 !important; border-radius: 10px !important;
     font-family: 'Inter', sans-serif !important;
  }
  .stSelectbox div[data-baseweb="select"] { background: #14141C !important; border-radius: 10px !important; }
  .stSlider [data-baseweb="slider"] { color: #8B5CF6; }

  .feedback-gentle { background: #4ADE8015; border-left: 3px solid #4ADE80;
                     padding: 1rem 1.2rem; border-radius: 0 10px 10px 0; margin: 0.5rem 0; }
  .feedback-harsh   { background: #FF4D4D15; border-left: 3px solid #FF4D4D;
                     padding: 1rem 1.2rem; border-radius: 0 10px 10px 0; margin: 0.5rem 0; }
  .insight  { background: #8B5CF615; border-left: 3px solid #8B5CF6;
              padding: 0.8rem 1.1rem; border-radius: 0 10px 10px 0; margin: 0.5rem 0; font-size: 0.88rem; }

  hr { border-color: #1F1F2B !important; }
  ::-webkit-scrollbar { width: 8px; height: 8px; }
  ::-webkit-scrollbar-track { background: #0B0B11; }
  ::-webkit-scrollbar-thumb { background: #2A2A38; border-radius: 4px; }
</style>
""", unsafe_allow_html=True)

ALL_QUESTIONS  = get_all_questions()
ALL_CATEGORIES = ["All Categories"] + list(QUESTION_BANK.keys())

def score_color(score):
    if score >= 80: return "#4ADE80"
    if score >= 65: return "#3DDBFF"
    if score >= 50: return "#F5A623"
    return "#FF4D4D"

# ── sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div style="font-family:\'Space Grotesk\',sans-serif; font-size:22px; font-weight:700; color:#EDEDF2;">◈ MirrorMind</div>', unsafe_allow_html=True)
    st.markdown('<div class="label-mono">AI INTERVIEW COCKPIT</div>', unsafe_allow_html=True)
    st.markdown("---")
    page = st.radio("", [
        "◉  Studio Home",
        "🎙  Live Practice",
        "📡  Webcam Tracking",
        "▤  Session Report",
        "⚗  A/B Feedback Lab",
        "🔍  Question Explorer",
    ], label_visibility="collapsed")
    st.markdown("---")
    if "session_scores" not in st.session_state:
        st.session_state.session_scores = []
    n = len(st.session_state.session_scores)
    avg = round(np.mean([s["overall_score"] for s in st.session_state.session_scores]),1) if n else 0
    st.markdown(f'<div class="label-mono">SESSION STATS</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="mono" style="font-size:13px;">Attempts: <span class="accent-text">{n}</span></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="mono" style="font-size:13px;">Avg Score: <span class="accent-text">{avg}</span></div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown(f'<div style="font-size:10px;color:#4B4B5D;">MirrorMind Studio v2.0<br>{len(ALL_QUESTIONS)} questions · {len(QUESTION_BANK)} categories<br>Built by Tejasvini Reddy</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: STUDIO HOME
# ─────────────────────────────────────────────────────────────────────────────
if page == "◉  Studio Home":
    studio_header("MIRRORMIND STUDIO", "Multi-modal AI interview cockpit · NLP + Computer Vision fusion", "SYSTEM READY")

    c1,c2,c3,c4 = st.columns(4)
    stats = [(str(len(ALL_QUESTIONS)),"QUESTIONS","Across 8 categories"),
             ("∞","CUSTOM Qs","Search & analyze any question"),
             ("4","NLP SIGNALS","STAR · fillers · confidence · pace"),
             ("LIVE","CV TRACKING","MediaPipe face mesh, real-time")]
    for col,(val,lbl,sub) in zip([c1,c2,c3,c4], stats):
        with col:
            st.markdown(f"""<div class="studio-card">
                <div class="value-big">{val}</div>
                <div class="label-mono" style="margin-top:6px">{lbl}</div>
                <div style="font-size:11px;color:#6B6B7D;margin-top:2px">{sub}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("")
    c1, c2 = st.columns([1.3,1])
    with c1:
        st.markdown('<div class="studio-card-glow">', unsafe_allow_html=True)
        st.markdown('<div class="label-mono">SYSTEM ARCHITECTURE</div>', unsafe_allow_html=True)
        st.markdown("""
<div style="font-family:'JetBrains Mono',monospace; font-size:12.5px; line-height:2; color:#A9A9BD; margin-top:10px;">
[ YOUR ANSWER ] ──────────────► NLP ENGINE<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;▼<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;STAR · FILLERS · CONFIDENCE · PACE<br><br>
[ YOUR WEBCAM ] ──────────────► CV ENGINE (MediaPipe)<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;▼<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;EYE CONTACT · BLINK RATE · STABILITY<br><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;└──────┬──────┘<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;▼<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;[ COMPOSITE SCORE + LIVE FEEDBACK ]
</div>
        """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="insight">⚡ <b>Why fusion matters:</b> 55% of interview impression is body language, 38% is tone/pace, only 7% is word choice. MirrorMind is one of the few tools scoring all three channels simultaneously.</div>', unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.markdown('<div class="label-mono">SIGNAL BREAKDOWN</div>', unsafe_allow_html=True)
        fig = go.Figure(go.Pie(labels=["Body Language","Tone/Pace","Words"], values=[55,38,7],
            hole=0.6, marker_colors=["#8B5CF6","#3DDBFF","#2A2A38"],
            textfont=dict(color="#EDEDF2", family="JetBrains Mono")))
        fig.update_layout(height=240, margin=dict(l=0,r=0,t=10,b=0),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(font=dict(color="#C4C4D4", size=10)), showlegend=True)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.markdown('<div class="label-mono">QUICK START</div>', unsafe_allow_html=True)
        st.markdown('<div style="font-size:13px;color:#A9A9BD;line-height:1.8;margin-top:8px;">1. Go to <span class="accent-text">Live Practice</span><br>2. Search ANY question or pick from 52<br>3. Type your answer, get instant NLP score<br>4. Try <span class="accent-text">Webcam Tracking</span> for body language</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: LIVE PRACTICE
# ─────────────────────────────────────────────────────────────────────────────
elif page == "🎙  Live Practice":
    studio_header("LIVE PRACTICE", "Search any question, type your answer, get real-time NLP scoring", "RECORDING")

    # ── search interface ──────────────────────────────────────────────────────
    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
    st.markdown('<div class="label-mono">FIND A QUESTION</div>', unsafe_allow_html=True)
    sc1, sc2 = st.columns([3,1])
    with sc1:
        search_q = st.text_input("Search", placeholder="Search 52 questions by topic, e.g. 'conflict', 'database design', 'failure'...",
                                 label_visibility="collapsed")
    with sc2:
        cat_filter = st.selectbox("Category", ALL_CATEGORIES, label_visibility="collapsed")
    st.markdown('</div>', unsafe_allow_html=True)

    results = search_questions(search_q, cat_filter if cat_filter != "All Categories" else None)

    # ── OR ask any custom question ────────────────────────────────────────────
    with st.expander("✦ Can't find it? Ask MirrorMind to analyze ANY custom question"):
        custom_text = st.text_input("Type any interview question you want to practice:",
                                    placeholder="e.g. How would you handle a customer escalation at 2am?")
        use_custom = st.button("Use this custom question →")

    if use_custom and custom_text.strip():
        question = make_custom_question(custom_text)
        st.session_state.active_question = question
    elif "active_question" not in st.session_state:
        st.session_state.active_question = results[0] if results else ALL_QUESTIONS[0]

    # question picker from results
    if results:
        st.markdown(f'<div class="label-mono">{len(results)} MATCHING QUESTIONS</div>', unsafe_allow_html=True)
        q_labels = [f"[{q['category']}] {q['question']}" for q in results[:30]]
        picked_idx = st.selectbox("Pick a question:", range(len(q_labels)),
                                  format_func=lambda i: q_labels[i], label_visibility="collapsed")
        if not use_custom:
            st.session_state.active_question = results[picked_idx]
    else:
        st.markdown('<div class="insight">No matches — try the custom question box above, or clear your search.</div>', unsafe_allow_html=True)

    question = st.session_state.active_question

    st.markdown(f"""<div class="studio-card-glow">
        <div class="label-mono">{question['category']}</div>
        <div style="font-size:1.15rem;font-weight:600;color:#EDEDF2;margin-top:8px;font-family:'Space Grotesk',sans-serif;">❝ {question['question']} ❞</div>
        <div style="font-size:12px;color:#6B6B7D;margin-top:10px;">Ideal structure: <span class="accent-text">{question['ideal_structure']}</span></div>
    </div>""", unsafe_allow_html=True)

    answer = st.text_area("Your answer:", height=180, key="answer_box",
                          placeholder="Type your answer as if speaking out loud...")

    c1, c2 = st.columns(2)
    with c1:
        duration = st.slider("Estimated speaking duration (seconds):", 10, 180, 45)
    with c2:
        feedback_style = st.radio("Feedback style:", ["Gentle Coach", "Direct Critic"], horizontal=True)
        style_key = "gentle" if feedback_style == "Gentle Coach" else "harsh"

    if st.button("▶  ANALYZE ANSWER", type="primary", use_container_width=True):
        if not answer.strip():
            st.error("Please write an answer first.")
        else:
            with st.spinner("Running NLP analysis..."):
                time.sleep(0.4)
                result = full_analysis(answer, question, duration_seconds=duration)

            if "error" in result:
                st.error(result["error"])
            else:
                st.session_state.session_scores.append(result)
                st.markdown("---")
                sc = result["overall_score"]
                col = score_color(sc)

                m1, m2 = st.columns([1,2])
                with m1:
                    live_score_meter(sc, "OVERALL SCORE", height=160)
                with m2:
                    waveform_bars(
                        [result["star_structure"]["star_score"],
                         result["keywords"]["keyword_score"],
                         max(0,100-result["fillers"]["filler_rate_pct"]*5),
                         100 if result["confidence"]["confidence_label"]=="Strong & Confident" else 60 if result["confidence"]["confidence_label"]=="Neutral" else 30],
                        ["STAR","KEYWORDS","CLARITY","CONFIDENCE"], height=140)

                msg = generate_feedback_message(sc, result["feedback"], style_key)
                css_class = "feedback-gentle" if style_key=="gentle" else "feedback-harsh"
                icon = "🌱" if style_key=="gentle" else "🎯"
                st.markdown(f'<div class="{css_class}">{icon} {msg}</div>', unsafe_allow_html=True)

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
                    st.markdown('<div class="label-mono">STAR STRUCTURE CHECK</div>', unsafe_allow_html=True)
                    for k,v in result["star_structure"]["star_components"].items():
                        pill = "pill-green" if v else "pill-red"
                        st.markdown(f'<span class="tag-pill {pill}">{"✓" if v else "✗"} {k.upper()}</span>', unsafe_allow_html=True)
                    st.markdown('</div>', unsafe_allow_html=True)
                with c2:
                    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
                    st.markdown('<div class="label-mono">KEYWORDS MATCHED</div>', unsafe_allow_html=True)
                    for kw in result["keywords"]["good_keywords_found"] or ["none found"]:
                        st.markdown(f'<span class="tag-pill pill-violet">{kw}</span>', unsafe_allow_html=True)
                    st.markdown('</div>', unsafe_allow_html=True)

                st.markdown('<div class="label-mono" style="margin-top:14px;">RECOMMENDATIONS</div>', unsafe_allow_html=True)
                for fb in result["feedback"]:
                    st.markdown(f'<div class="insight">💡 {fb}</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: WEBCAM TRACKING
# ─────────────────────────────────────────────────────────────────────────────
elif page == "📡  Webcam Tracking":
    studio_header("WEBCAM TRACKING", "Live MediaPipe face mesh — eye contact, blink rate, head stability", "CAMERA")

    tab1, tab2 = st.tabs(["📹  Live Camera", "🎭  Demo Profiles"])

    with tab1:
        st.markdown('<div class="insight">⚡ Click START below and allow camera access. MirrorMind tracks your face in real time and draws a live tracking indicator on your video feed.</div>', unsafe_allow_html=True)
        try:
            from streamlit_webrtc import webrtc_streamer, RTCConfiguration
            from live_components import live_webcam_transformer

            RTC_CONFIG = RTCConfiguration({"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]})
            TransformerClass = live_webcam_transformer()

            ctx = webrtc_streamer(
                key="mirrormind-live",
                video_transformer_factory=TransformerClass,
                rtc_configuration=RTC_CONFIG,
                media_stream_constraints={"video": True, "audio": False},
            )

            if ctx.video_transformer:
                if st.button("📊 Get Engagement Summary"):
                    analyzer = ctx.video_transformer.analyzer
                    if analyzer and analyzer.blink_history:
                        summary = analyzer.session_summary(duration_seconds=30)
                        st.session_state.last_facial_result = summary
                        st.success("Engagement summary captured!")
                        st.json(summary)
                    else:
                        st.warning("No face data yet — make sure your face is visible to the camera.")
        except Exception as e:
            st.markdown(f'<div class="insight">⚠️ Live webcam needs a browser with camera permissions and may require additional setup (TURN server) depending on your network. Error: {str(e)[:200]}</div>', unsafe_allow_html=True)
            st.markdown('<div class="insight">💡 Use the **Demo Profiles** tab to see exactly how scoring works without a camera.</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown("Select a behavior profile to see how MirrorMind's CV engine scores different interview presence styles:")
        profile = st.selectbox("Profile:", ["confident","neutral","nervous"],
                               format_func=lambda x: {"confident":"😊 Confident Candidate","neutral":"😐 Neutral Candidate","nervous":"😰 Nervous Candidate"}[x])

        if st.button("▶ RUN DEMO ANALYSIS", type="primary"):
            with st.spinner("Processing facial engagement signals..."):
                time.sleep(0.6)
                result = generate_synthetic_session(profile)
            st.session_state.last_facial_result = result

            st.markdown("---")
            m1, m2 = st.columns([1,2])
            with m1:
                live_score_meter(result["engagement_score"], "ENGAGEMENT", height=160)
            with m2:
                blink_score = 100 if result["blink_label"]=="Normal range" else 60
                waveform_bars(
                    [result["eye_contact_pct"], result["head_stability"],
                     min(result["smile_percentage"]*3,100), blink_score],
                    ["EYE CONTACT","STABILITY","SMILE","BLINK NORM"], height=140)

            st.markdown('<div class="label-mono" style="margin-top:14px;">INTERPRETATION</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="insight">👁️ Eye Contact: {result["eye_contact_pct"]}% — {"Excellent connection" if result["eye_contact_pct"]>70 else "Practice looking at the camera lens"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="insight">😊 Blink Rate: {result["blink_rate_per_min"]}/min — {result["blink_label"]}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="insight">🧍 Head Stability: {result["head_stability"]}/100 — {"Steady and composed" if result["head_stability"]>75 else "Some fidgeting — try sitting with both feet grounded"}</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: SESSION REPORT
# ─────────────────────────────────────────────────────────────────────────────
elif page == "▤  Session Report":
    studio_header("SESSION REPORT", "Your performance across all practice attempts", "ANALYSIS")

    if not st.session_state.session_scores:
        st.markdown('<div class="insight">No practice attempts yet. Go to Live Practice to begin.</div>', unsafe_allow_html=True)
    else:
        scores = st.session_state.session_scores
        avg_score = round(np.mean([s["overall_score"] for s in scores]),1)
        avg_star  = round(np.mean([s["star_structure"]["star_score"] for s in scores]),1)
        avg_fill  = round(np.mean([s["fillers"]["total_fillers"] for s in scores]),1)

        m1,m2,m3,m4 = st.columns(4)
        for col,(val,lbl) in zip([m1,m2,m3,m4], [
            (avg_score,"AVG SCORE"),(len(scores),"ATTEMPTS"),
            (f"{avg_star}%","AVG STAR"),(avg_fill,"AVG FILLERS")]):
            with col:
                st.markdown(f'<div class="studio-card"><div class="value-big" style="font-size:1.8rem">{val}</div><div class="label-mono" style="margin-top:6px">{lbl}</div></div>', unsafe_allow_html=True)

        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.markdown('<div class="label-mono">SCORE PROGRESSION</div>', unsafe_allow_html=True)
        progress_df = pd.DataFrame({"Attempt":range(1,len(scores)+1), "Score":[s["overall_score"] for s in scores]})
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=progress_df["Attempt"], y=progress_df["Score"], mode="lines+markers",
            line=dict(color="#8B5CF6", width=3), marker=dict(size=10, color="#A78BFA")))
        fig.add_hline(y=80, line_dash="dash", line_color="#4ADE80")
        fig.update_layout(height=320, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#C4C4D4"), yaxis_range=[0,100],
            xaxis=dict(gridcolor="#1F1F2B"), yaxis=dict(gridcolor="#1F1F2B"))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        if "last_facial_result" in st.session_state:
            st.markdown('<div class="studio-card">', unsafe_allow_html=True)
            st.markdown('<div class="label-mono">COMBINED VERBAL + NON-VERBAL SCORE</div>', unsafe_allow_html=True)
            verbal = avg_score
            facial = st.session_state.last_facial_result["engagement_score"]
            combined = round(verbal*0.6 + facial*0.4, 1)
            waveform_bars([verbal, facial, combined], ["VERBAL (60%)","NON-VERBAL (40%)","COMBINED"], height=150)
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.markdown('<div class="label-mono">ALL ATTEMPTS</div>', unsafe_allow_html=True)
        table = pd.DataFrame([{
            "#":i+1,"Score":s["overall_score"],"Grade":s["grade"],
            "STAR %":s["star_structure"]["star_score"],
            "Fillers":s["fillers"]["total_fillers"],
            "WPM":s["pace"]["wpm"]} for i,s in enumerate(scores)])
        st.dataframe(table, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

        if st.button("🗑 Clear Session"):
            st.session_state.session_scores = []
            st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: A/B FEEDBACK LAB
# ─────────────────────────────────────────────────────────────────────────────
elif page == "⚗  A/B Feedback Lab":
    studio_header("A/B FEEDBACK LAB", "Gentle vs Harsh feedback — which drives more improvement?", "EXPERIMENT")

    results = get_experiment_results()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""<div class="studio-card" style="border-left:3px solid #4ADE80">
            <div class="label-mono">🌱 GENTLE COACH</div>
            <div class="value-big" style="margin-top:8px;color:#4ADE80">{results['gentle']['avg_improvement']}</div>
            <div style="font-size:11px;color:#6B6B7D;">pts avg improvement (n={results['gentle']['n_users']})</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="studio-card" style="border-left:3px solid #FF4D4D">
            <div class="label-mono">🎯 DIRECT CRITIC</div>
            <div class="value-big" style="margin-top:8px;color:#FF8A8A">{results['harsh']['avg_improvement']}</div>
            <div style="font-size:11px;color:#6B6B7D;">pts avg improvement (n={results['harsh']['n_users']})</div>
        </div>""", unsafe_allow_html=True)

    if "retry_rate_pct" in results["gentle"]:
        st.markdown('<div class="studio-card">', unsafe_allow_html=True)
        st.markdown('<div class="label-mono">RETRY RATE — THE HIDDEN DRIVER</div>', unsafe_allow_html=True)
        waveform_bars([results["gentle"]["retry_rate_pct"], results["harsh"]["retry_rate_pct"]],
                     ["GENTLE","HARSH"], height=130)
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="insight">📊 {results.get("insight","")}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="insight">📈 Statistical significance: {results.get("statistical_significance","N/A")}</div>', unsafe_allow_html=True)

    st.markdown('<div class="label-mono" style="margin-top:18px;">SIDE-BY-SIDE COMPARISON</div>', unsafe_allow_html=True)
    sample_score, sample_issues = 52, ["Your answer is missing STAR structure","filler words used 6 times","hesitant language"]
    c1,c2 = st.columns(2)
    with c1:
        st.markdown(f'<div class="feedback-gentle">🌱 {generate_feedback_message(sample_score, sample_issues, "gentle")}</div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="feedback-harsh">🎯 {generate_feedback_message(sample_score, sample_issues, "harsh")}</div>', unsafe_allow_html=True)

    st.markdown('<div class="studio-card">', unsafe_allow_html=True)
    st.markdown('<div class="label-mono">METHODOLOGY</div>', unsafe_allow_html=True)
    st.markdown("""
<div style="font-size:13px;color:#A9A9BD;line-height:1.9;">
1. <b style="color:#EDEDF2">Hypothesis:</b> Feedback tone affects retention and improvement<br>
2. <b style="color:#EDEDF2">Metric:</b> Score delta between attempt 1→2, plus retry rate<br>
3. <b style="color:#EDEDF2">Segmentation:</b> Deterministic 50/50 hash-based assignment<br>
4. <b style="color:#EDEDF2">Result:</b> Gentle wins via 63% higher retry rate, not better content<br>
5. <b style="color:#EDEDF2">Recommendation:</b> Default gentle, offer harsh as opt-in
</div>""", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: QUESTION EXPLORER
# ─────────────────────────────────────────────────────────────────────────────
elif page == "🔍  Question Explorer":
    studio_header("QUESTION EXPLORER", f"Browse and search all {len(ALL_QUESTIONS)} questions", "DATABASE")

    sc1, sc2 = st.columns([3,1])
    with sc1:
        search_q = st.text_input("Search", placeholder="Search by keyword, topic, or category...", label_visibility="collapsed")
    with sc2:
        cat_filter = st.selectbox("Filter", ALL_CATEGORIES, label_visibility="collapsed")

    results = search_questions(search_q, cat_filter if cat_filter != "All Categories" else None)
    st.markdown(f'<div class="label-mono">{len(results)} RESULTS</div>', unsafe_allow_html=True)

    for q in results:
        with st.expander(f"[{q['category']}] {q['question']}"):
            st.markdown(f"**Ideal structure:** {q['ideal_structure']}")
            st.markdown(f"**Tip:** {q['tip']}")
            c1,c2 = st.columns(2)
            with c1:
                st.markdown("**✅ Good keywords:**")
                for kw in q["keywords_good"]:
                    st.markdown(f'<span class="tag-pill pill-green">{kw}</span>', unsafe_allow_html=True)
            with c2:
                st.markdown("**❌ Red flags:**")
                for kw in q["keywords_bad"]:
                    st.markdown(f'<span class="tag-pill pill-red">{kw}</span>', unsafe_allow_html=True)
