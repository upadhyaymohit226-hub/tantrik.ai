"""Animated Tantrik AI intro stage."""

import streamlit as st
import streamlit.components.v1 as components


_INTRO_HTML = """
<!doctype html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
* { box-sizing: border-box; }
html, body { width: 100%; height: 100%; margin: 0; overflow: hidden; }
body {
  display: grid; place-items: center; color: #382d32;
  background:
    radial-gradient(ellipse at 12% 18%, rgba(226, 190, 184, .56), transparent 38%),
    radial-gradient(ellipse at 84% 78%, rgba(190, 207, 188, .46), transparent 42%),
    linear-gradient(135deg, #fbf7f1, #f3e8e2 55%, #f5f2e9);
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif;
}
.mesh {
  position: absolute; inset: -35%; opacity: .2; filter: blur(72px);
  background: conic-gradient(from 100deg at 50% 50%, #c99898, #9fb6a3, #d7b6c3, #d9c7a8, #c99898);
  animation: mesh 18s ease-in-out infinite alternate;
}
.orb {
  position: absolute; width: 250px; height: 250px; border-radius: 50%;
  border: 1px solid rgba(165, 83, 88, .2); box-shadow: 0 0 90px rgba(165, 83, 88, .08);
}
.rune {
  position: absolute; color: rgba(145, 94, 86, .48); font-family: Georgia, serif;
  font-size: clamp(24px, 4vw, 46px); animation: float 6s ease-in-out infinite, pulse 4s ease-in-out infinite;
}
.r1 { left: 12%; top: 20%; animation-delay: -.6s; }
.r2 { right: 14%; top: 23%; animation-delay: -2s; }
.r3 { left: 18%; bottom: 18%; animation-delay: -3.2s; }
.r4 { right: 20%; bottom: 17%; animation-delay: -1.3s; }
.content {
  position: relative; z-index: 1; width: min(900px, 88%); text-align: center;
  padding: 48px 24px;
}
.brand {
  color: #9c5d5c; font-size: 12px; font-weight: 700; letter-spacing: .3em;
  text-transform: uppercase; margin-bottom: 30px;
}
h1 { margin: 0; font-family: Georgia, "Times New Roman", serif; font-weight: 500;
  font-size: clamp(39px, 7vw, 75px); letter-spacing: -.045em; line-height: 1.12; }
.line { display: block; }
.line-two { color: #a55358; }
.word { display: inline-block; margin: 0 .11em; opacity: 0;
  animation: reveal .8s cubic-bezier(.2,.8,.2,1) forwards; animation-delay: var(--delay); }
.sub { max-width: 560px; margin: 24px auto 0; color: #6d6268; font-size: 16px; line-height: 1.7;
  opacity: 0; animation: reveal .8s ease-out 1.9s forwards; }
.bottom {
  position: absolute; bottom: 25px; left: 0; right: 0; text-align: center;
  color: rgba(93, 76, 80, .56); font-size: 10px; letter-spacing: .23em; text-transform: uppercase;
}
@keyframes mesh { from { transform: rotate(0) scale(1); } to { transform: rotate(28deg) scale(1.13); } }
@keyframes float { 0%, 100% { transform: translateY(0) rotate(-5deg); } 50% { transform: translateY(-17px) rotate(6deg); } }
@keyframes pulse { 0%, 100% { opacity: .32; } 50% { opacity: .8; } }
@keyframes reveal { from { opacity: 0; transform: translateY(17px); filter: blur(7px); }
  to { opacity: 1; transform: translateY(0); filter: blur(0); } }
@media (max-width: 600px) {
  .content { width: 96%; padding: 34px 12px; }
  .sub { font-size: 14px; }
  .r1 { left: 5%; top: 12%; } .r2 { right: 5%; top: 13%; }
  .r3 { left: 7%; bottom: 12%; } .r4 { right: 8%; bottom: 11%; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; }
  .word, .sub { opacity: 1; }
}
</style>
</head>
<body>
  <div class="mesh"></div><div class="orb"></div>
  <span class="rune r1">ᛟ</span><span class="rune r2">✧</span>
  <span class="rune r3">☽</span><span class="rune r4">ᚱ</span>
  <main class="content">
    <div class="brand">Tantrik AI · Resume intelligence</div>
    <h1>
      <span class="line">
        <span class="word" style="--delay:.25s">Every</span>
        <span class="word" style="--delay:.38s">resume</span>
        <span class="word" style="--delay:.51s">hides</span>
        <span class="word" style="--delay:.64s">a</span>
        <span class="word" style="--delay:.77s">story.</span>
      </span>
      <span class="line line-two">
        <span class="word" style="--delay:1.04s">Let</span>
        <span class="word" style="--delay:1.17s">Tantrik</span>
        <span class="word" style="--delay:1.30s">AI</span>
        <span class="word" style="--delay:1.43s">reveal</span>
        <span class="word" style="--delay:1.56s">yours.</span>
      </span>
    </h1>
    <p class="sub">A private resume intelligence studio for remembering your story,
      sharpening your evidence, and meeting your next interview with clarity.</p>
  </main>
  <div class="bottom">Your story · Your signal · Your next move</div>
</body>
</html>
"""


def render_intro() -> None:
    """Render the animated hero and advance to resume upload."""
    placeholder = st.empty()
    with placeholder.container():
        components.html(_INTRO_HTML, height=500, scrolling=False)
        st.markdown(
            "<div class='intro-cta-caption'>Unlock the story inside your experience.</div>",
            unsafe_allow_html=True,
        )
        if st.button("✨ Parse My Resume", use_container_width=True, type="primary"):
            st.session_state.stage = "upload"
            st.rerun()
