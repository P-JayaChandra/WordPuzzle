/* Crossword Puzzle Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("cw-root");
  if (!root) return;

  const gridEl = document.getElementById("cw-grid");
  const acrossEl = document.getElementById("cw-across-list");
  const downEl = document.getElementById("cw-down-list");
  const checkBtn = document.getElementById("cw-btn-check");
  const submitBtn = document.getElementById("cw-btn-submit");
  const hintBtn = document.getElementById("wv-btn-hint");

  let latestState = null;
  let activeCell = { row: 0, col: 0 };
  let activeDir = "across";
  const inputMap = new Map();

  const shell = new WordVerseGameShell({
    slug: "crossword",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      latestState = state;
      renderGrid(state);
      renderClues(state);
    },
    onActionResult: (data, ok) => {
      if (ok && Array.isArray(data.wrong_cells)) {
        data.wrong_cells.forEach(([r, c]) => {
          const inp = inputMap.get(`${r},${c}`);
          if (inp) inp.classList.add("cw-wrong");
        });
      }
    },
  });

  function isCheckedCorrect(state, r, c) {
    return (state.checked_correct || []).some(([cr, cc]) => cr === r && cc === c);
  }

  function renderGrid(state) {
    gridEl.style.gridTemplateColumns = `repeat(${state.cols}, auto)`;
    gridEl.innerHTML = "";
    inputMap.clear();

    for (let r = 0; r < state.rows; r++) {
      for (let c = 0; c < state.cols; c++) {
        const wrap = document.createElement("div");
        wrap.className = "cw-cell-wrap";
        const val = state.user_grid[r][c];
        if (val === null) {
          const block = document.createElement("div");
          block.className = "cw-block";
          wrap.appendChild(block);
        } else {
          const num = state.numbers_grid[r][c];
          if (num) {
            const numSpan = document.createElement("span");
            numSpan.className = "cw-num";
            numSpan.textContent = num;
            wrap.appendChild(numSpan);
          }
          const inp = document.createElement("input");
          inp.type = "text";
          inp.maxLength = 1;
          inp.className = "cw-input";
          if (isCheckedCorrect(state, r, c)) inp.classList.add("cw-correct");
          inp.value = val || "";
          inp.disabled = Boolean(state.finished);
          inp.setAttribute("aria-label", `Row ${r + 1} Column ${c + 1}`);

          inp.addEventListener("focus", () => {
            activeCell = { row: r, col: c };
          });
          inp.addEventListener("input", (e) => {
            const cleaned = (e.target.value || "").replace(/[^a-zA-Z]/g, "").toUpperCase().slice(0, 1);
            e.target.value = cleaned;
            latestState.user_grid[r][c] = cleaned;
            inp.classList.remove("cw-wrong");
            if (cleaned) {
              WordVerseSound.click();
              moveNext(r, c, 1);
            }
          });
          inp.addEventListener("keydown", (e) => {
            if (e.key === "Backspace" && !inp.value) {
              e.preventDefault();
              moveNext(r, c, -1);
            } else if (e.key === "ArrowRight") {
              activeDir = "across";
              focusIfOpen(r, c + 1);
            } else if (e.key === "ArrowLeft") {
              activeDir = "across";
              focusIfOpen(r, c - 1);
            } else if (e.key === "ArrowDown") {
              activeDir = "down";
              focusIfOpen(r + 1, c);
            } else if (e.key === "ArrowUp") {
              activeDir = "down";
              focusIfOpen(r - 1, c);
            }
          });

          inputMap.set(`${r},${c}`, inp);
          wrap.appendChild(inp);
        }
        gridEl.appendChild(wrap);
      }
    }
  }

  function focusIfOpen(r, c) {
    const inp = inputMap.get(`${r},${c}`);
    if (inp) inp.focus();
  }

  function moveNext(r, c, delta) {
    const nr = activeDir === "down" ? r + delta : r;
    const nc = activeDir === "across" ? c + delta : c;
    focusIfOpen(nr, nc);
  }

  function renderClues(state) {
    const renderList = (container, clues, dir) => {
      container.innerHTML = "";
      clues.forEach((item) => {
        const div = document.createElement("div");
        div.className = "cw-clue-item small";
        div.innerHTML = `<span class="fw-bold text-info me-1">${item.number}.</span>${item.clue} <span class="text-secondary">(${item.length})</span>`;
        if (item.answer) {
          div.innerHTML += ` <span class="badge bg-success bg-opacity-25 ms-1">${item.answer}</span>`;
        }
        div.addEventListener("click", () => {
          activeDir = dir;
          focusIfOpen(item.row, item.col);
        });
        container.appendChild(div);
      });
    };
    renderList(acrossEl, state.across_clues || [], "across");
    renderList(downEl, state.down_clues || [], "down");
  }

  function readGridSnapshot() {
    if (!latestState) return [];
    const copy = [];
    for (let r = 0; r < latestState.rows; r++) {
      const rowArr = [];
      for (let c = 0; c < latestState.cols; c++) {
        const inp = inputMap.get(`${r},${c}`);
        rowArr.push(inp ? inp.value.toUpperCase() : null);
      }
      copy.push(rowArr);
    }
    return copy;
  }

  if (checkBtn) checkBtn.addEventListener("click", () => shell.sendAction("check", { grid: readGridSnapshot() }));
  if (submitBtn) submitBtn.addEventListener("click", () => shell.sendAction("submit", { grid: readGridSnapshot() }));
  if (hintBtn) hintBtn.addEventListener("click", () => shell.sendAction("hint", { row: activeCell.row, col: activeCell.col, grid: readGridSnapshot() }));

  shell.init();
});
