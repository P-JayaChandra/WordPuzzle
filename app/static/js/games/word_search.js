/* Word Search Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("ws-root");
  if (!root) return;

  const gridEl = document.getElementById("ws-grid");
  const wordsEl = document.getElementById("ws-word-list");
  const hintBtn = document.getElementById("wv-btn-hint");
  const giveUpBtn = document.getElementById("ws-btn-forfeit");
  const selStatusEl = document.getElementById("ws-selection-status");

  let startCell = null;
  let latestState = null;

  const shell = new WordVerseGameShell({
    slug: "word_search",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      latestState = state;
      startCell = null;
      renderGrid(state);
      renderWordList(state);
      if (selStatusEl) selStatusEl.textContent = "Click the start letter, then click the end letter.";
    },
  });

  function hasCoord(list, r, c) {
    return Array.isArray(list) && list.some((pair) => pair[0] === r && pair[1] === c);
  }

  function renderGrid(state) {
    gridEl.style.gridTemplateColumns = `repeat(${state.size}, 1fr)`;
    gridEl.innerHTML = "";
    for (let r = 0; r < state.size; r++) {
      for (let c = 0; c < state.size; c++) {
        const cell = document.createElement("button");
        cell.type = "button";
        cell.className = "ws-cell";
        cell.textContent = state.grid[r][c];
        cell.dataset.row = r;
        cell.dataset.col = c;
        if (hasCoord(state.found_cells, r, c)) cell.classList.add("found");
        if (hasCoord(state.hinted_cells, r, c)) cell.classList.add("hinted");
        if (startCell && startCell[0] === r && startCell[1] === c) cell.classList.add("selected");
        cell.addEventListener("click", () => handleCellClick(r, c));
        gridEl.appendChild(cell);
      }
    }
  }

  function renderWordList(state) {
    wordsEl.innerHTML = "";
    const foundSet = new Set(state.found_words || []);
    (state.words || []).forEach((w) => {
      const pill = document.createElement("span");
      pill.className = `ws-word-pill ${foundSet.has(w) ? "found" : ""}`;
      pill.textContent = w;
      wordsEl.appendChild(pill);
    });
  }

  function handleCellClick(r, c) {
    if (!latestState || latestState.finished || shell.paused) return;
    WordVerseSound.click();
    if (!startCell) {
      startCell = [r, c];
      renderGrid(latestState);
      if (selStatusEl) selStatusEl.textContent = `Start: (${r + 1}, ${c + 1}). Now click the end letter.`;
      return;
    }
    const endCell = [r, c];
    const start = startCell;
    startCell = null;
    shell.sendAction("select", { start, end: endCell });
  }

  if (hintBtn) hintBtn.addEventListener("click", () => shell.sendAction("hint"));
  if (giveUpBtn) giveUpBtn.addEventListener("click", () => shell.sendAction("forfeit"));

  shell.init();
});
