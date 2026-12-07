/* Vocabulary Quiz Frontend Controller */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("vq-root");
  if (!root) return;

  const progressEl = document.getElementById("vq-progress-badge");
  const typeEl = document.getElementById("vq-type-badge");
  const promptEl = document.getElementById("vq-prompt");
  const optionsEl = document.getElementById("vq-options");
  const hintBtn = document.getElementById("wv-btn-hint");

  const shell = new WordVerseGameShell({
    slug: "vocab_quiz",
    difficulty: root.dataset.difficulty,
    mode: root.dataset.mode,
    resumeToken: root.dataset.resumeToken,
    onRender: (state) => {
      if (progressEl) progressEl.textContent = `Question ${state.current_index} / ${state.total_questions}`;
      if (typeEl) typeEl.textContent = state.q_type || "Vocabulary";
      if (promptEl) promptEl.textContent = state.prompt || "";

      optionsEl.innerHTML = "";
      const eliminated = new Set(state.eliminated || []);
      (state.options || []).forEach((opt, idx) => {
        const col = document.createElement("div");
        col.className = "col-md-6";
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "mcq-option-btn";
        btn.disabled = state.finished || eliminated.has(opt);
        btn.innerHTML = `<span class="badge bg-info bg-opacity-25 me-2">${String.fromCharCode(65 + idx)}</span> ${opt}`;
        btn.addEventListener("click", () => shell.sendAction("answer", { choice: opt }));
        col.appendChild(btn);
        optionsEl.appendChild(col);
      });
    },
  });

  if (hintBtn) hintBtn.addEventListener("click", () => shell.sendAction("hint"));
  shell.init();
});
