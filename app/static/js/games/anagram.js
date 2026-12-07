/* Anagram Master Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("anagram-root");
  if (!root) return;

  const tilesEl = document.getElementById("anagram-tiles");
  const answerEl = document.getElementById("anagram-answer-box");
  const stageEl = document.getElementById("anagram-stage-badge");
  const metaEl = document.getElementById("anagram-meta");
  const submitBtn = document.getElementById("anagram-btn-submit");
  const clearBtn = document.getElementById("anagram-btn-clear");
  const backBtn = document.getElementById("anagram-btn-back");
  const skipBtn = document.getElementById("anagram-btn-skip");
  const hintBtn = document.getElementById("wv-btn-hint");

  let pickedIndices = [];
  let latestState = null;

  const shell = new WordVerseGameShell({
    slug: "anagram",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      latestState = state;
      pickedIndices = [];
      renderStage(state);
    },
  });

  function renderStage(state) {
    if (stageEl) stageEl.textContent = `Word ${state.current_stage} / ${state.total_stages}`;
    if (metaEl) {
      let info = `<span class="badge bg-primary bg-opacity-25 border border-primary me-2">${state.pos || "word"}</span>`;
      info += `<span class="text-secondary small">Attempts on stage: ${state.stage_attempts}</span>`;
      if (state.prefix_hint) info += `<span class="ms-2 badge bg-info bg-opacity-25 border border-info">Starts with: ${state.prefix_hint}</span>`;
      if (state.meaning_hint) info += `<div class="mt-2 small text-info"><i class="bi bi-lightbulb me-1"></i>${state.meaning_hint}</div>`;
      metaEl.innerHTML = info;
    }
    renderTiles();
    renderAnswer();
  }

  function renderTiles() {
    tilesEl.innerHTML = "";
    const letters = (latestState?.scrambled || "").split("");
    letters.forEach((ch, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "letter-tile-btn";
      btn.textContent = ch;
      btn.disabled = pickedIndices.includes(idx) || latestState?.finished;
      btn.addEventListener("click", () => {
        WordVerseSound.click();
        pickedIndices.push(idx);
        renderTiles();
        renderAnswer();
      });
      tilesEl.appendChild(btn);
    });
  }

  function renderAnswer() {
    const letters = (latestState?.scrambled || "").split("");
    const word = pickedIndices.map((i) => letters[i]).join("");
    answerEl.textContent = word || "CLICK OR TYPE LETTERS";
  }

  function submitGuess() {
    if (!latestState || latestState.finished) return;
    const letters = latestState.scrambled.split("");
    const word = pickedIndices.map((i) => letters[i]).join("");
    shell.sendAction("guess", { word });
  }

  if (submitBtn) submitBtn.addEventListener("click", submitGuess);
  if (clearBtn) clearBtn.addEventListener("click", () => { pickedIndices = []; renderTiles(); renderAnswer(); });
  if (backBtn) backBtn.addEventListener("click", () => { pickedIndices.pop(); renderTiles(); renderAnswer(); });
  if (skipBtn) skipBtn.addEventListener("click", () => shell.sendAction("skip"));
  if (hintBtn) hintBtn.addEventListener("click", () => shell.sendAction("hint"));

  document.addEventListener("keydown", (e) => {
    if (!latestState || latestState.finished || shell.paused) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "SELECT") return;
    if (e.key === "Enter") {
      e.preventDefault();
      submitGuess();
    } else if (e.key === "Backspace") {
      e.preventDefault();
      pickedIndices.pop();
      renderTiles();
      renderAnswer();
    } else if (/^[a-zA-Z]$/.test(e.key)) {
      const ch = e.key.toUpperCase();
      const letters = latestState.scrambled.split("");
      const idx = letters.findIndex((l, i) => l === ch && !pickedIndices.includes(i));
      if (idx !== -1) {
        WordVerseSound.click();
        pickedIndices.push(idx);
        renderTiles();
        renderAnswer();
      }
    }
  });

  shell.init();
});
