// Top-down drawing of the battlefield, scaled to fit its container.

export function createBoard(canvas) {
  const container = canvas.parentElement;
  let state = null;
  let cell = 1;

  function draw() {
    if (!state) return;
    const { width, height, tokens } = state;
    cell = Math.floor(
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

    drawBorders(ctx, state.borders || [], width, height, cell);
    for (const token of tokens) drawToken(ctx, token, cell);
  }

  new ResizeObserver(draw).observe(container);

  return {
    update(newState) {
      state = newState;
      draw();
    },
    state() {
      return state;
    },
    cellFromEvent(event) {
      if (!state) return null;
      const rect = canvas.getBoundingClientRect();
      const localX = event.clientX - rect.left;
      const localY = event.clientY - rect.top;
      const x = Math.floor(localX / cell);
      const y = Math.floor(localY / cell);
      if (x < 0 || x >= state.width || y < 0 || y >= state.height) return null;
      return { x, y };
    },
    borderFromEvent(event) {
      if (!state) return null;
      const rect = canvas.getBoundingClientRect();
      const localX = event.clientX - rect.left;
      const localY = event.clientY - rect.top;
      const verticalDistance = Math.abs((localX / cell) - Math.round(localX / cell));
      const horizontalDistance = Math.abs((localY / cell) - Math.round(localY / cell));
      if (verticalDistance <= horizontalDistance) {
        const x = Math.max(0, Math.min(state.width, Math.round(localX / cell)));
        const y = Math.max(0, Math.min(state.height - 1, Math.floor(localY / cell)));
        return { side: "v", x, y };
      }
      const x = Math.max(0, Math.min(state.width - 1, Math.floor(localX / cell)));
      const y = Math.max(0, Math.min(state.height, Math.round(localY / cell)));
      return { side: "h", x, y };
    },
  };
}

function drawBorders(ctx, borders, width, height, cell) {
  for (const border of borders) {
    ctx.save();
    ctx.lineWidth = border.kind === "window" ? 3 : 5;
    ctx.strokeStyle =
      border.kind === "wall" ? "#111318"
      : border.kind === "window" ? "#66c2d5"
      : border.open ? "#d5b25a" : "#f0c36a";
    if (border.kind === "door" && border.open) {
      ctx.setLineDash([cell * 0.18, cell * 0.12]);
    }
    ctx.beginPath();
    if (border.side === "v") {
      ctx.moveTo(border.x * cell, border.y * cell);
      ctx.lineTo(border.x * cell, (border.y + 1) * cell);
    } else {
      ctx.moveTo(border.x * cell, border.y * cell);
      ctx.lineTo((border.x + 1) * cell, border.y * cell);
    }
    ctx.stroke();
    ctx.restore();
  }
}

function drawToken(ctx, token, cell) {
  ctx.save();
  if (token.hidden) ctx.globalAlpha = 0.35;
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

  if (cell >= 36) {
    ctx.rotate(-(token.facing * Math.PI) / 4);
    ctx.fillStyle = "#ffffff";
    ctx.globalAlpha = token.hidden ? 0.35 : 1;
    ctx.font = `600 ${Math.max(9, Math.floor(cell * 0.16))}px system-ui`;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText(token.name, 0, cell * 0.42);
  }
  ctx.restore();
}
