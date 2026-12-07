/* Wordle Challenge Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("wordle-root");
  if (!root) return;

  const boardEl = document.getElementById("wordle-board");
  const kbEl = document.getElementById("wordle-keyboard");
  const hintTrayEl = document.getElementById("wordle-hint-tray");
  const hintBtn = document.getElementById("wv-btn-hint");

  let currentGuess = "";
  let latestState = null;

  const KEY_ROWS = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
    ["ENTER", "Z", "X", "C", "V", "B", "N", "M", "BACK"],
  ];

  const shell = new WordVerseGameShell({
    slug: "wordle",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      latestState = state;
      if (state.finished) currentGuess = "";
      renderBoard(state);
      renderKeyboard(state);
      renderHints(state);
    },
    onActionResult: (data, ok) => {
      if (!ok && boardEl && latestState) {
        const activeRow = boardEl.children[latestState.guesses.length];
        if (activeRow) {
          activeRow.classList.remove("shake");
          void activeRow.offsetWidth;
          activeRow.classList.add("shake");
        }
      } else if (ok && data.guess) {
        currentGuess = "";
      }
    },
  });

  function renderBoard(state) {
    boardEl.innerHTML = "";
    const activeRowIdx = state.guesses.length;
    for (let r = 0; r < state.max_attempts; r++) {
      const row = document.createElement("div");
      row.className = "wordle-row";
      const guessed = state.guesses[r];
      const evalRow = state.evaluations[r];

      for (let c = 0; c < state.word_length; c++) {
        const tile = document.createElement("div");
        tile.className = "wordle-tile";
        if (guessed) {
          tile.textContent = guessed[c] || "";
          tile.classList.add(evalRow[c] || "absent");
        } else if (r === activeRowIdx && !state.finished) {
          const ch = currentGuess[c] || "";
          tile.textContent = ch;
          if (ch) tile.classList.add("filled");
        }
        row.appendChild(tile);
      }
      boardEl.appendChild(row);
    }
  }

  function renderKeyboard(state) {
    kbEl.innerHTML = "";
    KEY_ROWS.forEach((rowKeys) => {
      const rowEl = document.createElement("div");
      rowEl.className = "wv-key-row";
      rowKeys.forEach((keyLabel) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "wv-key";
        if (keyLabel === "ENTER" || keyLabel === "BACK") btn.classList.add("wide");
        const status = state.keyboard?.[keyLabel];
        if (status) btn.classList.add(status);
        btn.textContent = keyLabel === "BACK" ? "⌫" : keyLabel;
        btn.setAttribute("aria-label", keyLabel);
        btn.addEventListener("click", () => handleKey(keyLabel));
        rowEl.appendChild(btn);
      });
      kbEl.appendChild(rowEl);
    });
  }

  function renderHints(state) {
    if (!hintTrayEl) return;
    const entries = Object.entries(state.revealed_positions || {});
    if (entries.length === 0) {
      hintTrayEl.textContent = "No hints revealed yet.";
    } else {
      hintTrayEl.innerHTML = entries
        .map(([idx, ch]) => `<span class="badge bg-info bg-opacity-25 border border-info me-1">Pos ${Number(idx) + 1}: ${ch}</span>`)
        .join("");
    }
  }

  function handleKey(key) {
    if (!latestState || latestState.finished || shell.paused) return;
    if (key === "BACK" || key === "BACKSPACE") {
      if (currentGuess.length > 0) {
        currentGuess = currentGuess.slice(0, -1);
        WordVerseSound.click();
        renderBoard(latestState);
      }
    } else if (key === "ENTER") {
      shell.sendAction("guess", { guess: currentGuess });
    } else if (/^[A-Z]$/.test(key) && currentGuess.length < latestState.word_length) {
      currentGuess += key;
      WordVerseSound.click();
      renderBoard(latestState);
    }
  }

  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e.key === "Enter") {
      e.preventDefault();
      handleKey("ENTER");
    } else if (e.key === "Backspace") {
      e.preventDefault();
      handleKey("BACK");
    } else if (/^[a-zA-Z]$/.test(e.key)) {
      handleKey(e.key.toUpperCase());
    }
  });

  if (hintBtn) {
    hintBtn.addEventListener("click", () => shell.sendAction("hint"));
  }

  shell.init();
});
