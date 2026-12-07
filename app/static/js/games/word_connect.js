/* Word Connect Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("wc-root");
  if (!root) return;

  const wheelEl = document.getElementById("wc-wheel");
  const targetsEl = document.getElementById("wc-targets");
  const bonusEl = document.getElementById("wc-bonus-list");
  const previewEl = document.getElementById("wc-current-word");
  const levelBadgeEl = document.getElementById("wc-level-badge");
  const submitBtn = document.getElementById("wc-btn-submit");
  const clearBtn = document.getElementById("wc-btn-clear");
  const shuffleBtn = document.getElementById("wc-btn-shuffle");
  const hintBtn = document.getElementById("wv-btn-hint");

  let selectedIndices = [];
  let latestState = null;

  const shell = new WordVerseGameShell({
    slug: "word_connect",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      latestState = state;
      selectedIndices = [];
      renderWheel(state);
      renderTargets(state);
      renderBonus(state);
      updatePreview();
      if (levelBadgeEl) levelBadgeEl.textContent = `Level ${state.current_level} / ${state.total_levels}`;
    },
  });

  function renderWheel(state) {
    wheelEl.innerHTML = "";
    const letters = state.letters || [];
    const radius = 92;
    const cx = 130;
    const cy = 130;

    letters.forEach((ch, idx) => {
      const angle = (idx / Math.max(1, letters.length)) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(angle) * radius;
      const y = cy + Math.sin(angle) * radius;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `wheel-node ${selectedIndices.includes(idx) ? "used" : ""}`;
      btn.style.left = `${x}px`;
      btn.style.top = `${y}px`;
      btn.textContent = ch;
      btn.addEventListener("click", () => toggleIndex(idx));
      wheelEl.appendChild(btn);
    });
  }

  function renderTargets(state) {
    targetsEl.innerHTML = "";
    (state.targets || []).forEach((item) => {
      const card = document.createElement("div");
      card.className = `px-3 py-2 rounded-3 border ${item.found ? "bg-success bg-opacity-25 border-success text-white" : "bg-dark bg-opacity-50 border-secondary border-opacity-25 text-info"} fw-bold`;
      card.style.letterSpacing = "0.2em";
      card.textContent = item.word;
      targetsEl.appendChild(card);
    });
  }

  function renderBonus(state) {
    const bonus = state.bonus_words || [];
    bonusEl.innerHTML = bonus.length
      ? bonus.map((b) => `<span class="badge bg-primary bg-opacity-25 border border-primary me-1 mb-1">${b}</span>`).join("")
      : '<span class="text-secondary small">Extra dictionary words appear here for bonus points.</span>';
  }

  function toggleIndex(idx) {
    if (!latestState || latestState.finished || shell.paused) return;
    WordVerseSound.click();
    if (selectedIndices.includes(idx)) {
      if (selectedIndices[selectedIndices.length - 1] === idx) {
        selectedIndices.pop();
      }
    } else {
      selectedIndices.push(idx);
    }
    renderWheel(latestState);
    updatePreview();
  }

  function updatePreview() {
    if (!latestState) return;
    const word = selectedIndices.map((i) => latestState.letters[i]).join("");
    previewEl.textContent = word || "TAP LETTERS";
  }

  function submitCurrent() {
    if (!latestState || latestState.finished) return;
    const word = selectedIndices.map((i) => latestState.letters[i]).join("");
    selectedIndices = [];
    renderWheel(latestState);
    updatePreview();
    shell.sendAction("submit", { word });
  }

  if (submitBtn) submitBtn.addEventListener("click", submitCurrent);
  if (clearBtn) clearBtn.addEventListener("click", () => {
    selectedIndices = [];
    if (latestState) renderWheel(latestState);
    updatePreview();
  });
  if (shuffleBtn) shuffleBtn.addEventListener("click", () => shell.sendAction("shuffle"));
  if (hintBtn) hintBtn.addEventListener("click", () => shell.sendAction("hint"));

  document.addEventListener("keydown", (e) => {
    if (!latestState || latestState.finished || shell.paused) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "SELECT") return;
    if (e.key === "Enter") {
      e.preventDefault();
      submitCurrent();
    } else if (e.key === "Backspace") {
      e.preventDefault();
      selectedIndices.pop();
      renderWheel(latestState);
      updatePreview();
    } else if (/^[a-zA-Z]$/.test(e.key)) {
      const ch = e.key.toUpperCase();
      const idx = latestState.letters.findIndex((l, i) => l === ch && !selectedIndices.includes(i));
      if (idx !== -1) toggleIndex(idx);
    }
  });

  shell.init();
});
