/* WordVerse Zero-Dependency Canvas Bar & Line Chart Renderer */

const WordVerseCharts = (() => {
  function drawBarChart(canvasId, labels, values, accentColor = "#7c3aed") {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !canvas.getContext) return;
    const ctx = canvas.getContext("2d");
    const width = canvas.width = canvas.clientWidth || 520;
    const height = canvas.height = 200;

    ctx.clearRect(0, 0, width, height);
    const padL = 38;
    const padR = 14;
    const padT = 18;
    const padB = 30;
    const chartW = width - padL - padR;
    const chartH = height - padT - padB;
    const maxVal = Math.max(10, ...values);

    // Horizontal grid lines
    ctx.strokeStyle = "rgba(148, 163, 184, 0.16)";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const y = padT + (chartH / 4) * i;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(width - padR, y);
      ctx.stroke();
    }

    const n = Math.max(1, values.length);
    const step = chartW / n;
    const barW = Math.max(8, Math.min(28, step * 0.56));

    const grad = ctx.createLinearGradient(0, padT, 0, height - padB);
    grad.addColorStop(0, "#38bdf8");
    grad.addColorStop(1, accentColor);

    ctx.font = "11px Segoe UI, sans-serif";
    ctx.textAlign = "center";

    values.forEach((val, idx) => {
      const barH = (val / maxVal) * chartH;
      const x = padL + step * idx + (step - barW) / 2;
      const y = padT + chartH - barH;
      ctx.fillStyle = grad;
      ctx.beginPath();
      if (ctx.roundRect) {
        ctx.roundRect(x, y, barW, Math.max(2, barH), [5, 5, 0, 0]);
      } else {
        ctx.rect(x, y, barW, Math.max(2, barH));
      }
      ctx.fill();

      ctx.fillStyle = "#94a3b8";
      if (n <= 10 || idx % 2 === 0) {
        ctx.fillText(String(labels[idx] || ""), x + barW / 2, height - 10);
      }
    });

    ctx.textAlign = "right";
    ctx.fillStyle = "#94a3b8";
    ctx.fillText(String(maxVal), padL - 6, padT + 6);
    ctx.fillText("0", padL - 6, padT + chartH);
  }

  return { drawBarChart };
})();

window.WordVerseCharts = WordVerseCharts;
