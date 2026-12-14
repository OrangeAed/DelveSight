// Top-down drawing of the battlefield, scaled to fit its container.

export function createBoard(canvas) {
  const container = canvas.parentElement;
  let state = null;

  function draw() {
    if (!state) return;
    const { width, height, tokens } = state;
    const cell = Math.floor(
      Math.min(container.clientWidth / width, container.clientHeight / height),
    );
    if (cell < 1) return;

    const ratio = window.devicePixelRatio || 1;
    canvas.style.width = `${cell * width}px`;
    canvas.style.height = `${cell * height}px`;
    canvas.width = cell * width * ratio;
    canvas.height = cell * height * ratio;
    const ctx = canvas.getContext("2d");
    ctx.scale(ratio, ratio);

    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        ctx.fillStyle = (x + y) % 2 ? "#2b303b" : "#303643";
        ctx.fillRect(x * cell, y * cell, cell, cell);
      }
    }

    for (const token of tokens) drawToken(ctx, token, cell);
  }

  new ResizeObserver(draw).observe(container);

  return {
    update(newState) {
      state = newState;
      draw();
    },
  };
}

function drawToken(ctx, token, cell) {
  ctx.save();
  ctx.translate((token.x + 0.5) * cell, (token.y + 0.5) * cell);

  ctx.fillStyle = token.color;
  ctx.beginPath();
  ctx.arc(0, 0, cell * 0.38, 0, Math.PI * 2);
  ctx.fill();

  // Arrow showing which way the token faces (0 = north, 45 degrees per step).
  ctx.rotate((token.facing * Math.PI) / 4);
  ctx.fillStyle = "#ffffff";
  ctx.beginPath();
  ctx.moveTo(0, -cell * 0.3);
  ctx.lineTo(cell * 0.18, cell * 0.08);
  ctx.lineTo(-cell * 0.18, cell * 0.08);
  ctx.closePath();
  ctx.fill();

  ctx.restore();
}
