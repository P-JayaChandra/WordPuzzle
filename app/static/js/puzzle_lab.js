/* WordVerse Puzzle Lab: same-origin requests only; no API keys or external services. */
(() => {
  "use strict";
  const byId = (id) => document.getElementById(id);
  const setMessage = (node, message, isError = false) => {
    node.textContent = message;
    node.classList.toggle("text-danger", isError);
    node.classList.toggle("text-secondary", !isError);
  };
  const request = async (url) => {
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    const payload = await response.json();
    if (!response.ok || !payload.ok) throw new Error(payload.error || "Request failed.");
    return payload;
  };
  const run = (button, output, task, render) => {
    button.addEventListener("click", async () => {
      button.disabled = true;
      setMessage(output, "Working…");
      try { render(await task()); }
      catch (error) { setMessage(output, error.message || "Something went wrong.", true); }
      finally { button.disabled = false; }
    });
  };

  run(byId("ladder-run"), byId("ladder-result"), () => {
    const start = encodeURIComponent(byId("ladder-start").value.trim());
    const goal = encodeURIComponent(byId("ladder-goal").value.trim());
    return request(`/puzzle-lab/api/ladder?start=${start}&goal=${goal}`);
  }, (data) => setMessage(byId("ladder-result"), `${data.path.join(" → ")} (${data.moves} moves)`));

  run(byId("analyze-run"), byId("analyze-result"), () => {
    const word = encodeURIComponent(byId("analyze-word").value.trim());
    return request(`/puzzle-lab/api/analyze?word=${word}`);
  }, (data) => {
    const p = data.profile;
    const repeated = Object.entries(p.repeated_letters).map(([letter, count]) => `${letter}×${count}`).join(", ") || "none";
    setMessage(byId("analyze-result"), `${p.word}: ${p.length} letters · ${p.vowels} vowels · ${p.consonants} consonants · repeats: ${repeated} · anagrams: ${data.anagrams.join(", ") || "none"}`);
  });

  run(byId("rack-run"), byId("rack-result"), () => {
    const letters = encodeURIComponent(byId("rack-letters").value.trim());
    return request(`/puzzle-lab/api/rack?letters=${letters}`);
  }, (data) => setMessage(byId("rack-result"), `${data.count} matches: ${data.words.join(", ") || "none"}`));

  run(byId("daily-run"), byId("daily-result"), () => request("/puzzle-lab/api/daily"), (data) => {
    const pack = data.pack;
    const lines = pack.challenges.map((item) => `${item.title} (${item.difficulty})`).join(" · ");
    setMessage(byId("daily-result"), `${pack.date}: ${lines}`);
  });
})();
