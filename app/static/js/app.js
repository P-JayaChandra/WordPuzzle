/* WordVerse Shared Frontend Utilities */

const WordVerseApp = (() => {
  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  async function apiPost(url, payload = {}) {
    const response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
      },
      body: JSON.stringify(payload),
    });
    const data = await response.json().catch(() => ({ ok: false, error: "Invalid server response." }));
    return { status: response.status, ok: response.ok && data.ok !== false, data };
  }

  function animateValue(el, start, end, duration = 450) {
    if (!el) return;
    if (document.body.classList.contains("reduced-motion") || start === end) {
      el.textContent = Number(end).toLocaleString();
      return;
    }
    const startTime = performance.now();
    function step(now) {
      const progress = Math.min(1, (now - startTime) / duration);
      const current = Math.round(start + (end - start) * progress);
      el.textContent = current.toLocaleString();
      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        el.classList.add("bump");
        setTimeout(() => el.classList.remove("bump"), 220);
      }
    }
    requestAnimationFrame(step);
  }

  function formatMMSS(seconds) {
    const s = Math.max(0, Math.floor(seconds));
    const mins = Math.floor(s / 60);
    const rem = s % 60;
    return `${String(mins).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }

  return { apiPost, animateValue, formatMMSS };
})();

window.WordVerseApp = WordVerseApp;
