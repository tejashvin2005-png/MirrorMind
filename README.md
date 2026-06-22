# ◈ MirrorMind Studio v2 — AI Interview Cockpit

> Multi-modal AI that analyses what you say AND how you say it.
> Live webcam face tracking + searchable 52-question bank + unlimited custom questions.

Built by **Tejasvini Reddy Kalluru** | OCI Certified AI Professional

---

## What's New in v2

- **52 curated questions across 8 categories** (Behavioral, ML/AI, Software, Product/PM, Data Science, Leadership, Case Studies, HR) — up from 12 in v1
- **Full-text search** — search any question by keyword, topic, or tag, not just dropdown browsing
- **Unlimited custom questions** — type ANY interview question and MirrorMind builds a live analyzable scoring model for it on the fly
- **Live webcam face tracking** via `streamlit-webrtc` — real MediaPipe face mesh runs on your actual camera feed, not just demo mode
- **Broadcast-studio visual design** — dark cockpit aesthetic, animated VU-meter score gauges, live "equalizer" bar charts, pulsing recording indicators — built to feel like a real-time instrument panel, not a templated dashboard

---

## What This Is

MirrorMind Studio scores **both** verbal and non-verbal interview signals:

1. **NLP Answer Analysis** — STAR method detection, filler words, confidence vs hedging language, speaking pace, keyword relevance
2. **Live Facial Engagement Tracking** — real webcam MediaPipe face mesh: eye contact, blink rate, smile %, head stability
3. **A/B Feedback Experiment** — gentle vs harsh coaching tone, with a real counterintuitive finding (gentle wins via retry rate, not content quality)
4. **Session Reports** — combined verbal + non-verbal scoring with progress tracking

---

## Project Structure

```
mirrormind2/
├── questions/
│   └── question_bank.py      # 52 questions, 8 categories, full-text search + custom question builder
├── answer_analyzer.py         # NLP: STAR detection, fillers, confidence, pace
├── facial_analyzer.py         # CV: MediaPipe face mesh engagement scoring
├── live_components.py         # Custom HTML/JS: VU-meters, waveform bars, live webcam transformer
├── ab_experiment.py           # A/B test: gentle vs harsh feedback
├── dashboard.py                # Main Streamlit app — broadcast studio UI, 6 pages
├── requirements.txt
└── README.md
```

---

## Quickstart

```bash
pip install -r requirements.txt
streamlit run dashboard.py
```
Opens at **http://localhost:8501**

**For live webcam tracking:** allow camera permissions when prompted in the browser. If WebRTC connection fails (common on restrictive networks/firewalls), use the Demo Profiles tab instead — same underlying scoring engine, simulated input.

---

## Pages

| Page | What it does |
|------|---------------|
| ◉ Studio Home | System architecture diagram, signal breakdown |
| 🎙 Live Practice | Search 52 questions OR type any custom question, get instant NLP scoring |
| 📡 Webcam Tracking | Live MediaPipe face tracking on your real camera, or demo profiles |
| ▤ Session Report | Combined score, progress chart, all-attempts table |
| ⚗ A/B Feedback Lab | Gentle vs Harsh feedback experiment with real statistical framing |
| 🔍 Question Explorer | Full-text search across all questions with keyword tags |

---

## The Search & Custom Question System

Unlike v1's fixed dropdown, v2 lets you:
- **Search** any of 52 questions by typing keywords ("conflict", "database design", "failure")
- **Filter** by category
- **Type ANY question** not in the bank — `make_custom_question()` infers relevant good/bad keyword patterns from the question's topic (conflict, leadership, failure, design, etc.) so it can still be scored meaningfully

---

## Live Webcam Architecture

```
[Browser Camera] → WebRTC → MirrorMindTransformer.recv()
                                    │
                                    ▼
                          MediaPipe Face Mesh (468 landmarks)
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
              Eye Aspect Ratio  Mouth Aspect    Iris Gaze Position
              (blink detection)  (smile)        (eye contact)
                    │               │               │
                    └───────────────┴───────────────┘
                                    ▼
                        Session Summary (engagement score)
```

---

## Disclaimer
MirrorMind provides practice feedback only. It does not guarantee interview outcomes. Always supplement with mock interviews from real people.
