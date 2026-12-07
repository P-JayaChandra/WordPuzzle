/* Spelling Challenge Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("spelling-root");
  if (!root) return;

  const progressEl = document.getElementById("sp-progress-badge");
  const streakEl = document.getElementById("sp-streak-badge");
  const maskedEl = document.getElementById("sp-masked-word");
  const meaningEl = document.getElementById("sp-meaning");
  const optionsEl = document.getElementById("sp-options");
  const hintBtn = document.getElementById("wv-btn-hint");

  const shell = new WordVerseGameShell({
    slug: "spelling",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      if (progressEl) progressEl.textContent = `Question ${state.current_index} / ${state.total_questions}`;
      if (streakEl) streakEl.textContent = `Streak: ${state.round_streak}`;
      if (maskedEl) maskedEl.textContent = state.masked || "";
      if (meaningEl) meaningEl.textContent = `${state.pos ? `[${state.pos}] ` : ""}${state.meaning || ""}`;

      optionsEl.innerHTML = "";
      const eliminated = new Set(state.eliminated || []);
      (state.options || []).forEach((opt, idx) => {
        const col = document.createElement("div");
        col.className = "col-md-6";
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "mcq-option-btn";
        btn.disabled = state.finished || eliminated.has(opt);
        btn.innerHTML = `<span class="badge bg-primary bg-opacity-25 me-2">${idx + 1}</span> ${opt}`;
        btn.addEventListener("click", () => shell.sendAction("answer", { choice: opt }));
        col.appendChild(btn);
        optionsEl.appendChild(col);
      });
    },
  });

  if (hintBtn) hintBtn.addEventListener("click", () => shell.sendAction("hint"));
  shell.init();
});
