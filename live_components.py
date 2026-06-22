"""
MirrorMind Studio — Live UI Components
Custom HTML/JS components for real-time, broadcast-studio-style interactions.
"""
import streamlit.components.v1 as components
import json

def live_score_meter(score: float, label: str, height: int = 140):
    """
    Animated VU-meter style score gauge — the signature visual element.
    Renders as a vertical bar that fills/glows like a studio audio meter.
    """
    color = "#FF8A3D" if score < 50 else "#FFD23D" if score < 75 else "#3DDBFF"
    glow  = color
    pct   = max(0, min(100, score))

    html = f"""
    <div style="font-family:'JetBrains Mono',monospace; display:flex; flex-direction:column; align-items:center; gap:8px;">
      <div style="position:relative; width:54px; height:{height}px; background:#16161F;
                  border:1px solid #2A2A38; border-radius:6px; overflow:hidden;">
        <div id="meter-fill" style="position:absolute; bottom:0; left:0; width:100%; height:0%;
                    background:linear-gradient(180deg, {color}, {color}AA);
                    box-shadow: 0 0 16px {glow}99;
                    transition: height 1.1s cubic-bezier(.16,1,.3,1);"></div>
        <div style="position:absolute; inset:0; background-image:repeating-linear-gradient(
                    0deg, transparent, transparent 11px, rgba(255,255,255,0.04) 11px, rgba(255,255,255,0.04) 12px);"></div>
      </div>
      <div style="font-size:22px; font-weight:700; color:{color}; letter-spacing:-0.5px;">{score:.0f}</div>
      <div style="font-size:9px; color:#6B6B7D; text-transform:uppercase; letter-spacing:1.5px;">{label}</div>
    </div>
    <script>
      setTimeout(function() {{
        var el = document.getElementById('meter-fill');
        if (el) el.style.height = '{pct}%';
      }}, 100);
    </script>
    """
    components.html(html, height=height+60)


def live_typing_analyzer(placeholder_text: str = "Start speaking your answer...", key: str = "live_input"):
    """
    Live text input that shows a real-time 'studio recording' indicator
    and word/filler count as the user types — no submit button needed to see signal.
    """
    html = f"""
    <div style="font-family:'JetBrains Mono',monospace;">
      <div style="display:flex; align-items:center; gap:8px; margin-bottom:10px;">
        <div id="rec-dot" style="width:9px; height:9px; border-radius:50%; background:#FF4D4D;
                    box-shadow:0 0 10px #FF4D4D; animation: pulse 1.4s infinite;"></div>
        <span style="color:#8B8B9E; font-size:11px; letter-spacing:1px;">LIVE ANALYSIS</span>
        <span id="word-count" style="margin-left:auto; color:#3DDBFF; font-size:12px;">0 words</span>
      </div>
      <textarea id="live-textarea" placeholder="{placeholder_text}"
        style="width:100%; min-height:140px; background:#0F0F16; color:#EDEDF2;
               border:1px solid #2A2A38; border-radius:8px; padding:14px;
               font-family:'JetBrains Mono',monospace; font-size:14px; line-height:1.6;
               resize:vertical; outline:none;"
        oninput="document.getElementById('word-count').innerText =
                 (this.value.trim() ? this.value.trim().split(/\\s+/).length : 0) + ' words';"
      ></textarea>
    </div>
    <style>
      @keyframes pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.3; }}
      }}
    </style>
    """
    components.html(html, height=210)


def studio_header(title: str, subtitle: str, status: str = "ON AIR"):
    """Broadcast-style header bar with live status indicator."""
    html = f"""
    <div style="font-family:'JetBrains Mono',monospace; display:flex; align-items:center;
                justify-content:space-between; padding:14px 20px; background:#0F0F16;
                border:1px solid #2A2A38; border-radius:10px; margin-bottom:16px;">
      <div>
        <div style="color:#EDEDF2; font-size:18px; font-weight:700; letter-spacing:-0.3px;">{title}</div>
        <div style="color:#6B6B7D; font-size:11px; margin-top:2px;">{subtitle}</div>
      </div>
      <div style="display:flex; align-items:center; gap:6px; padding:5px 12px;
                  background:#1A0F0F; border:1px solid #3D1F1F; border-radius:20px;">
        <div style="width:7px; height:7px; border-radius:50%; background:#FF4D4D;
                    animation: blink 1.5s infinite;"></div>
        <span style="color:#FF8A8A; font-size:10px; letter-spacing:1.5px; font-weight:600;">{status}</span>
      </div>
    </div>
    <style>
      @keyframes blink {{ 0%,100%{{opacity:1}} 50%{{opacity:0.25}} }}
    </style>
    """
    components.html(html, height=80)


def waveform_bars(values: list, labels: list, height: int = 100):
    """Render a row of animated bar-chart 'equalizer' style bars for sub-scores."""
    bars_html = ""
    colors = ["#FF8A3D", "#FFD23D", "#3DDBFF", "#A78BFA", "#4ADE80"]
    for i, (v, l) in enumerate(zip(values, labels)):
        c = colors[i % len(colors)]
        bars_html += f"""
        <div style="display:flex; flex-direction:column; align-items:center; gap:6px; flex:1;">
          <div style="position:relative; width:100%; max-width:36px; height:{height}px;
                      background:#16161F; border-radius:4px; overflow:hidden; border:1px solid #2A2A38;">
            <div style="position:absolute; bottom:0; width:100%; height:0%; background:{c};
                        box-shadow:0 0 10px {c}88; border-radius:4px 4px 0 0;
                        transition:height 1s cubic-bezier(.16,1,.3,1) {i*0.08}s;"
                 class="bar-fill" data-target="{v}"></div>
          </div>
          <div style="font-size:13px; font-weight:700; color:{c};">{v:.0f}</div>
          <div style="font-size:8px; color:#6B6B7D; text-align:center; text-transform:uppercase; letter-spacing:0.5px;">{l}</div>
        </div>
        """

    html = f"""
    <div style="font-family:'JetBrains Mono',monospace; display:flex; gap:10px; padding:10px 0;">
      {bars_html}
    </div>
    <script>
      setTimeout(function() {{
        document.querySelectorAll('.bar-fill').forEach(function(el) {{
          el.style.height = el.getAttribute('data-target') + '%';
        }});
      }}, 150);
    </script>
    """
    components.html(html, height=height+60)


def live_webcam_transformer():
    """
    Returns a streamlit-webrtc VideoTransformer class that draws
    MediaPipe face mesh dots directly onto the live video feed,
    and accumulates engagement metrics in real time.
    """
    import av
    import numpy as np
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from facial_analyzer import FacialAnalyzer, MEDIAPIPE_AVAILABLE

    class MirrorMindTransformer:
        def __init__(self):
            self.analyzer = FacialAnalyzer() if MEDIAPIPE_AVAILABLE else None
            self.frame_count = 0

        def recv(self, frame):
            img = frame.to_ndarray(format="bgr24")
            self.frame_count += 1

            if self.analyzer is not None and self.frame_count % 2 == 0:
                result = self.analyzer.analyze_frame(img)
                self.analyzer.add_frame_result(result)

                if result.get("face_detected"):
                    h, w = img.shape[:2]
                    import cv2
                    label = "TRACKING" if result.get("looking_at_camera") else "LOOK AT CAMERA"
                    cv_color = (80, 220, 100) if result.get("looking_at_camera") else (60, 165, 245)
                    cv2.putText(img, label, (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                               0.7, cv_color, 2, cv2.LINE_AA)
                    nose_x = int(result["head_pos"][0] * w)
                    nose_y = int(result["head_pos"][1] * h)
                    cv2.circle(img, (nose_x, nose_y), 4, cv_color, -1)

            return av.VideoFrame.from_ndarray(img, format="bgr24")

    return MirrorMindTransformer


def studio_pulse_badge(text: str, active: bool = True):
    """Small inline pulsing status badge."""
    color = "#4ADE80" if active else "#6B6B7D"
    html = f"""
    <div style="display:inline-flex; align-items:center; gap:6px; font-family:'JetBrains Mono',monospace;">
      <div style="width:7px; height:7px; border-radius:50%; background:{color};
                  {'animation: pulse2 1.4s infinite;' if active else ''}"></div>
      <span style="color:{color}; font-size:10px; letter-spacing:1px;">{text}</span>
    </div>
    <style>
      @keyframes pulse2 {{ 0%,100%{{opacity:1}} 50%{{opacity:0.3}} }}
    </style>
    """
    components.html(html, height=24)
