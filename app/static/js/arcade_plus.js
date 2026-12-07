(() => {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const title = $("#arcade-title");
  const prompt = $("#arcade-prompt");
  const content = $("#arcade-content");
  const feedback = $("#arcade-feedback");
  const submit = $("#arcade-submit");
  const hint = $("#arcade-hint");
  const next = $("#arcade-new");
  const difficulty = $("#arcade-difficulty");
  let activeGame = null;
  let currentPuzzle = null;

  async function post(url, payload = {}) {
    const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
    const response = await fetch(url, {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-CSRFToken": csrf},
      body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (!response.ok || !data.ok) throw new Error(data.error || "Request failed.");
    return data;
  }

  function renderInput(puzzle) {
    content.replaceChildren();
    if (puzzle.choices) {
      const group = document.createElement("div");
      puzzle.choices.forEach((choice, index) => {
        const label = document.createElement("label");
        label.className = "arcade-choice";
        const input = document.createElement("input");
        input.type = "radio"; input.name = "arcade-choice"; input.value = choice;
        if (index === 0) input.checked = true;
        label.append(input, document.createTextNode(choice));
        group.append(label);
      });
      content.append(group);
      return;
    }
    if (puzzle.words) {
      const group = document.createElement("div");
      puzzle.words.forEach((word) => {
        const label = document.createElement("label");
        label.className = "arcade-choice";
        const input = document.createElement("input");
        input.type = "radio"; input.name = "arcade-choice"; input.value = word;
        label.append(input, document.createTextNode(word));
        group.append(label);
      });
      content.append(group);
      return;
    }
    if (puzzle.game === "word_morph") {
      const note = document.createElement("p");
      note.className = "arcade-inline-note";
      note.textContent = `Start: ${puzzle.start_word.toUpperCase()} · Target: ${puzzle.target_word.toUpperCase()} · Enter the full chain separated by commas.`;
      content.append(note);
    }
    if (puzzle.display) {
      const word = document.createElement("div");
      word.className = "arcade-word mb-3"; word.textContent = puzzle.display;
      content.append(word);
    }
    const input = document.createElement("input");
    input.className = "form-control arcade-answer";
    input.id = "arcade-answer"; input.autocomplete = "off";
    input.placeholder = puzzle.game === "word_chain" ? `Word beginning with ${puzzle.required_letter.toUpperCase()}` :
      puzzle.game === "word_morph" ? "cold, cord, card, ..." : "Type your answer";
    input.maxLength = 100;
    content.append(input);
    input.focus();
  }

  async function start(game) {
    try {
      const data = await post("/arcade-plus/api/start", {game, difficulty: difficulty.value});
      activeGame = game; currentPuzzle = data.puzzle;
      title.textContent = game.replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase());
      prompt.textContent = data.puzzle.prompt;
      renderInput(data.puzzle);
      feedback.textContent = "";
      submit.disabled = false; hint.disabled = false; next.disabled = false;
    } catch (error) { feedback.textContent = error.message; }
  }

  function getAnswer() {
    const selected = document.querySelector('input[name="arcade-choice"]:checked');
    if (selected) return selected.value;
    return $("#arcade-answer")?.value || "";
  }

  async function sendAnswer() {
    if (!activeGame) return;
    try {
      const result = await post("/arcade-plus/api/answer", {answer: getAnswer()});
      feedback.textContent = result.correct
        ? `Correct! +${result.score} points${result.explanation ? " · " + result.explanation : ""}`
        : "Not quite. Try again or use a hint.";
    } catch (error) { feedback.textContent = error.message; }
  }

  $("#arcade-game-list").addEventListener("click", (event) => {
    const card = event.target.closest("[data-game]");
    if (card) start(card.dataset.game);
  });
  submit.addEventListener("click", sendAnswer);
  $("#arcade-hint").addEventListener("click", async () => {
    try { const result = await post("/arcade-plus/api/hint"); feedback.textContent = `Hint ${result.hints_used}/3: ${result.hint}`; }
    catch (error) { feedback.textContent = error.message; }
  });
  next.addEventListener("click", () => activeGame && start(activeGame));
  content.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && event.target.id === "arcade-answer") sendAnswer();
  });
})();
