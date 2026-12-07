/* WordVerse Local Web Audio Synthesizer (zero external audio files or APIs) */

const WordVerseSound = (() => {
  let ctx = null;
  const STORAGE_KEY = "wordverse_sound_enabled";

  function getEnabled() {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored === null) {
      const serverDefault = document.body?.dataset?.soundDefault;
      return serverDefault !== "false";
    }
    return stored === "true";
  }

  function setEnabled(enabled) {
    localStorage.setItem(STORAGE_KEY, enabled ? "true" : "false");
    updateButtons();
  }

  function toggle() {
    const next = !getEnabled();
    setEnabled(next);
    if (next) playTone(660, 0.08, "sine", 0.08);
    return next;
  }

  function ensureContext() {
    if (!ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) ctx = new AudioCtx();
    }
    if (ctx && ctx.state === "suspended") {
      ctx.resume().catch(() => {});
    }
    return ctx;
  }

  function playTone(freq, duration = 0.09, type = "sine", volume = 0.08, delay = 0) {
    if (!getEnabled()) return;
    const audioCtx = ensureContext();
    if (!audioCtx) return;

    const now = audioCtx.currentTime + delay;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    gain.gain.setValueAtTime(volume, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start(now);
    osc.stop(now + duration + 0.02);
  }

  function click() { playTone(520, 0.045, "triangle", 0.05); }
  function hint() { playTone(740, 0.08, "sine", 0.07); playTone(988, 0.12, "sine", 0.06, 0.07); }
  function error() { playTone(190, 0.14, "sawtooth", 0.05); }
  function success() {
    playTone(523.25, 0.09, "triangle", 0.07, 0);
    playTone(659.25, 0.11, "triangle", 0.07, 0.08);
    playTone(783.99, 0.16, "triangle", 0.07, 0.16);
  }
  function victory() {
    [523.25, 659.25, 783.99, 1046.5].forEach((note, idx) => {
      playTone(note, 0.16, "triangle", 0.08, idx * 0.09);
    });
  }

  function updateButtons() {
    const on = getEnabled();
    document.querySelectorAll("[data-sound-toggle]").forEach((btn) => {
      const icon = btn.querySelector("i");
      const label = btn.querySelector("[data-sound-label]");
      if (icon) icon.className = on ? "bi bi-volume-up-fill" : "bi bi-volume-mute-fill";
      if (label) label.textContent = on ? "Sound On" : "Muted";
      btn.setAttribute("aria-pressed", String(!on));
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    updateButtons();
    document.querySelectorAll("[data-sound-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => toggle());
    });
  });

  return { click, hint, error, success, victory, toggle, getEnabled, setEnabled };
})();

window.WordVerseSound = WordVerseSound;
