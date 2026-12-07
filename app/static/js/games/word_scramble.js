/* Word Scramble Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("scramble-root");
  if (!root) return;

  const progressEl = document.getElementById("wsr-progress-badge");
  const streakEl = document.getElementById("wsr-streak-badge");
  const catEl = document.getElementById("wsr-category-badge");
  const tilesEl = document.getElementById("wsr-tiles");
  const answerEl = document.getElementById("wsr-answer-box");
  const hintTextEl = document.getElementById("wsr-hint-text");
  const submitBtn = document.getElementById("wsr-btn-submit");
  const clearBtn = document.getElementById("wsr-btn-clear");
  const skipBtn = document.getElementById("wsr-btn-skip");
  const hintBtn = document.getElementById("wv-btn-hint");

  let pickedIndices = [];
  let latestState = null;

  const shell = new WordVerseGameShell({
    slug: "word_scramble",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      latestState = state;
      pickedIndices = [];
      if (progressEl) progressEl.textContent = `Word ${state.current_index} / ${state.total_puzzles}`;
      if (streakEl) streakEl.textContent = `Streak: ${state.current_streak} (Best ${state.best_streak})`;
      if (catEl) catEl.textContent = state.category || "General";
      if (hintTextEl) {
        hintTextEl.textContent = state.masked_hint ? `Hint: ${state.masked_hint}` : "";
      }
      renderTiles();
      renderAnswer();
    },
  });

  function renderTiles() {
    tilesEl.innerHTML = "";
    (latestState?.scrambled || "").split("").forEach((ch, idx) => {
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
    answerEl.textContent = word || "UNSCRAMBLE THE WORD";
  }

  function submitGuess() {
    if (!latestState || latestState.finished) return;
    const letters = latestState.scrambled.split("");
    const word = pickedIndices.map((i) => letters[i]).join("");
    shell.sendAction("guess", { word });
  }

  if (submitBtn) submitBtn.addEventListener("click", submitGuess);
  if (clearBtn) clearBtn.addEventListener("click", () => { pickedIndices = []; renderTiles(); renderAnswer(); });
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
