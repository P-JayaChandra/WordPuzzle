/* WordVerse Shared Game Session Shell: Timer, Pause/Resume, Status, Result Modal */

class WordVerseGameShell {
  constructor(config) {
    this.slug = config.slug;
    this.difficulty = config.difficulty || "intermediate";
    this.mode = config.mode || "practice";
    this.resumeToken = config.resumeToken || "";
    this.onRender = config.onRender;
    this.onActionResult = config.onActionResult || (() => {});

    this.sessionToken = null;
    this.elapsedSeconds = 0;
    this.timeLimitSeconds = 300;
    this.paused = false;
    this.finished = false;
    this.currentScore = 0;
    this.timerHandle = null;

    this.timerEl = document.getElementById("wv-timer");
    this.scoreEl = document.getElementById("wv-live-score");
    this.feedbackEl = document.getElementById("wv-feedback");
    this.pauseOverlay = document.getElementById("wv-pause-overlay");

    this._bindControls();
  }

  _bindControls() {
    const pauseBtn = document.getElementById("wv-btn-pause");
    const resumeBtn = document.getElementById("wv-btn-resume");
    const restartBtn = document.getElementById("wv-btn-new-round");
    const diffSelect = document.getElementById("wv-select-difficulty");
    const modeSelect = document.getElementById("wv-select-mode");

    if (pauseBtn) pauseBtn.addEventListener("click", () => this.pause());
    if (resumeBtn) resumeBtn.addEventListener("click", () => this.resume());
    if (restartBtn) restartBtn.addEventListener("click", () => this.startNewRound());

    if (diffSelect) {
      diffSelect.value = this.difficulty;
      diffSelect.addEventListener("change", () => {
        this.difficulty = diffSelect.value;
        this.startNewRound();
      });
    }
    if (modeSelect) {
      modeSelect.value = this.mode;
      modeSelect.addEventListener("change", () => {
        this.mode = modeSelect.value;
        this.startNewRound();
      });
    }
  }

  async init() {
    await this.startSession(this.resumeToken);
  }

  async startNewRound() {
    this.resumeToken = "";
    await this.startSession("");
  }

  async startSession(resumeToken = "") {
    this.stopTimer();
    this.finished = false;
    this.paused = false;
    if (this.pauseOverlay) this.pauseOverlay.classList.remove("active");
    this.setFeedback("", "info");

    const { ok, data } = await WordVerseApp.apiPost(`/api/games/${this.slug}/start`, {
      difficulty: this.difficulty,
      mode: this.mode,
      resume_token: resumeToken,
    });

    if (!ok) {
      this.setFeedback(data.error || "Unable to start puzzle.", "danger");
      return;
    }

    this.sessionToken = data.session_token;
    this.difficulty = data.difficulty;
    this.mode = data.mode;
    this.elapsedSeconds = data.elapsed_seconds || 0;
    this.timeLimitSeconds = data.time_limit_seconds || 300;

    const diffSelect = document.getElementById("wv-select-difficulty");
    const modeSelect = document.getElementById("wv-select-mode");
    if (diffSelect) diffSelect.value = this.difficulty;
    if (modeSelect) modeSelect.value = this.mode;

    this.updateScore(data.state?.score || 0);
    this.onRender(data.state);
    this.startTimer();
  }

  async sendAction(action, payload = {}) {
    if (!this.sessionToken || this.finished || this.paused) return null;
    const { ok, data } = await WordVerseApp.apiPost(
      `/api/games/session/${this.sessionToken}/action`,
      {
        action,
        elapsed_seconds: this.elapsedSeconds,
        ...payload,
      }
    );

    if (!ok) {
      WordVerseSound.error();
      this.setFeedback(data.error || "Invalid move.", "danger");
      this.onActionResult(data, false);
      return data;
    }

    if (action === "hint") {
      WordVerseSound.hint();
    } else if (data.finished && data.won) {
      WordVerseSound.victory();
    } else if (data.finished) {
      WordVerseSound.error();
    } else {
      WordVerseSound.success();
    }

    if (data.message) {
      this.setFeedback(data.message, data.finished && !data.won ? "warning" : "success");
    }

    if (data.state) {
      this.updateScore(data.state.score || 0);
      this.onRender(data.state);
    }

    this.onActionResult(data, true);

    if (data.finished) {
      this.finished = true;
      this.stopTimer();
      this.showResultModal(data);
    }
    return data;
  }

  async pause() {
    if (!this.sessionToken || this.finished || this.paused) return;
    this.paused = true;
    this.stopTimer();
    if (this.pauseOverlay) this.pauseOverlay.classList.add("active");
    await WordVerseApp.apiPost(`/api/games/session/${this.sessionToken}/pause`, {
      elapsed_seconds: this.elapsedSeconds,
    });
  }

  async resume() {
    if (!this.sessionToken || this.finished || !this.paused) return;
    await WordVerseApp.apiPost(`/api/games/session/${this.sessionToken}/resume`, {});
    this.paused = false;
    if (this.pauseOverlay) this.pauseOverlay.classList.remove("active");
    this.startTimer();
  }

  startTimer() {
    this.stopTimer();
    this.renderTimer();
    this.timerHandle = setInterval(async () => {
      if (this.paused || this.finished) return;
      this.elapsedSeconds += 1;
      this.renderTimer();
      if (this.elapsedSeconds >= this.timeLimitSeconds) {
        this.stopTimer();
        this.finished = true;
        const { data } = await WordVerseApp.apiPost(
          `/api/games/session/${this.sessionToken}/timeout`,
          {}
        );
        WordVerseSound.error();
        if (data.state) this.onRender(data.state);
        this.showResultModal(data);
      }
    }, 1000);
  }

  stopTimer() {
    if (this.timerHandle) {
      clearInterval(this.timerHandle);
      this.timerHandle = null;
    }
  }

  renderTimer() {
    if (!this.timerEl) return;
    const remaining = Math.max(0, this.timeLimitSeconds - this.elapsedSeconds);
    this.timerEl.textContent = WordVerseApp.formatMMSS(remaining);
    this.timerEl.classList.toggle("urgent", remaining <= 20 && !this.finished);
  }

  updateScore(newScore) {
    if (!this.scoreEl) return;
    const prev = this.currentScore;
    this.currentScore = Number(newScore || 0);
    WordVerseApp.animateValue(this.scoreEl, prev, this.currentScore);
  }

  setFeedback(msg, tone = "info") {
    if (!this.feedbackEl) return;
    if (!msg) {
      this.feedbackEl.className = "alert d-none mb-3";
      this.feedbackEl.textContent = "";
      return;
    }
    const map = {
      info: "alert-info",
      success: "alert-success",
      warning: "alert-warning",
      danger: "alert-danger",
    };
    this.feedbackEl.className = `alert ${map[tone] || "alert-info"} py-2 px-3 mb-3`;
    this.feedbackEl.textContent = msg;
  }

  showResultModal(data) {
    const modalEl = document.getElementById("wv-result-modal");
    if (!modalEl || typeof bootstrap === "undefined") return;

    const comp = data.completion || {};
    const won = Boolean(comp.won ?? data.won);
    const titleEl = document.getElementById("wv-res-title");
    const subtitleEl = document.getElementById("wv-res-subtitle");
    const scoreEl = document.getElementById("wv-res-score");
    const xpEl = document.getElementById("wv-res-xp");
    const accEl = document.getElementById("wv-res-acc");
    const timeEl = document.getElementById("wv-res-time");
    const extraEl = document.getElementById("wv-res-extra");

    if (titleEl) titleEl.textContent = won ? "Victory!" : "Round Complete";
    if (subtitleEl) subtitleEl.textContent = data.message || (won ? "Great puzzle mastery!" : "Review the solution and try another round.");
    if (scoreEl) scoreEl.textContent = Number(comp.score ?? data.score ?? 0).toLocaleString();
    if (xpEl) xpEl.textContent = `+${Number(comp.xp_earned ?? 0).toLocaleString()} XP`;
    if (accEl) accEl.textContent = `${Number(comp.accuracy ?? data.accuracy ?? 0).toFixed(1)}%`;
    if (timeEl) timeEl.textContent = WordVerseApp.formatMMSS(comp.duration_seconds ?? this.elapsedSeconds);

    if (extraEl) {
      let html = "";
      if (comp.leveled_up) {
        html += `<div class="alert alert-success py-2 mb-2"><i class="bi bi-stars me-1"></i><strong>Level Up!</strong> Reached Level ${comp.new_level} (${comp.rank_title})</div>`;
      }
      if (Array.isArray(comp.unlocked_achievements) && comp.unlocked_achievements.length > 0) {
        html += `<div class="mb-2"><div class="small text-info fw-semibold mb-1">Badges Unlocked:</div>`;
        comp.unlocked_achievements.forEach((a) => {
          html += `<span class="badge bg-primary bg-opacity-25 border border-primary me-1 mb-1"><i class="bi ${a.icon} me-1"></i>${a.name} (+${a.xp_reward} XP)</span>`;
        });
        html += `</div>`;
      }
      if (data.state?.target) {
        html += `<div class="p-2 rounded bg-dark bg-opacity-50 border border-secondary border-opacity-25 small"><strong>Word:</strong> ${data.state.target} — ${data.state.meaning || ""}</div>`;
      }
      extraEl.innerHTML = html;
    }

    const playAgainBtn = document.getElementById("wv-res-play-again");
    if (playAgainBtn) {
      playAgainBtn.onclick = () => {
        bootstrap.Modal.getOrCreateInstance(modalEl).hide();
        this.startNewRound();
      };
    }

    bootstrap.Modal.getOrCreateInstance(modalEl).show();
  }
}

window.WordVerseGameShell = WordVerseGameShell;
