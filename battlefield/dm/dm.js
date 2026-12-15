import { createBoard } from "/static/board.js";
import { connect } from "/static/connection.js";
import { bindControls } from "/static/controls.js";

const board = createBoard(document.querySelector("#board"));
const status = document.querySelector("#status");
const players = document.querySelector("#players");
const qr = document.querySelector("#qr");
const select = document.querySelector("#url");
const help = document.querySelector("#join-help");
const borderHelp = document.querySelector("#border-help");
const tokenForm = document.querySelector("#token-form");
const tokenName = document.querySelector("#token-name");
const tokenColor = document.querySelector("#token-color");
const tokenHidden = document.querySelector("#token-hidden");
const tokenList = document.querySelector("#token-list");
const canvas = document.querySelector("#board");

let borderTool = "wall";
let selectedTokenId = null;
let latestState = null;

const borderNames = {
  wall: "wall",
  window: "window",
  door: "door",
  erase: "erase",
};

for (const button of document.querySelectorAll("[data-border]")) {
  button.addEventListener("click", () => {
    borderTool = button.dataset.border;
    selectedTokenId = null;
    document.querySelectorAll("[data-border]").forEach((item) => {
      item.classList.toggle("active", item === button);
    });
    borderHelp.textContent =
      borderTool === "erase"
        ? "Click a border to erase it."
        : `Click a border to place or toggle a ${borderNames[borderTool]}${borderTool === "door" ? " (closed/open)" : ""}.`;
  });
}

tokenForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const name = tokenName.value.trim();
  if (!name || !latestState) return;
  connection.send({
    type: "add_token",
    name,
    x: latestState.width / 2 | 0,
    y: latestState.height / 2 | 0,
    color: tokenColor.value,
    hidden: tokenHidden.checked,
  });
  tokenName.value = "";
  tokenHidden.checked = false;
});

function renderTokens(tokens) {
  tokenList.replaceChildren();
  for (const token of tokens) {
    const row = document.createElement("div");
    row.className = "token-row";

    const swatch = document.createElement("span");
    swatch.className = "swatch";
    swatch.style.background = token.color;
    swatch.style.opacity = token.hidden ? "0.35" : "1";

    const content = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = `${token.name}${selectedTokenId === token.id ? " (moving)" : ""}`;
    const position = document.createElement("div");
    position.className = "hint";
    position.textContent = `Square (${token.x + 1}, ${token.y + 1})${token.hidden ? " - hidden" : ""}`;
    const actions = document.createElement("div");
    actions.className = "token-actions";

    for (const [label, action, extra] of [
      ["Move", "move", {}],
      [token.hidden ? "Show" : "Hide", "hidden", { hidden: !token.hidden }],
      [token.id === "hero" ? "" : "Remove", "remove", {}],
    ]) {
      if (!label) continue;
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("click", () => {
        if (action === "move") {
          selectedTokenId = token.id;
          borderHelp.textContent = `Selected ${token.name}: click a square to move it.`;
        } else if (action === "hidden") {
          connection.send({
            type: "set_token_hidden",
            token_id: token.id,
            hidden: extra.hidden,
          });
        } else {
          connection.send({ type: "remove_token", token_id: token.id });
          if (selectedTokenId === token.id) selectedTokenId = null;
        }
        if (action === "move") renderTokens(latestState?.tokens || []);
      });
      actions.append(button);
    }

    content.append(title, position, actions);
    row.append(swatch, content);
    tokenList.append(row);
  }
}

function showQr() {
  qr.src = `/dm/qr.svg?url=${encodeURIComponent(select.value)}`;
}

async function loadUrls() {
  const { urls } = await (await fetch("/dm/urls")).json();
  const previous = select.value;
  select.replaceChildren(...urls.map((url) => new Option(url, url)));
  if (urls.includes(previous)) select.value = previous;
  select.hidden = qr.hidden = urls.length === 0;
  if (urls.length === 0) {
    help.textContent = "No network found. Connect the laptop to Wi-Fi, then reload.";
    return;
  }
  help.textContent =
    urls.length > 1
      ? "Scan to join. If a phone can't load the page, try another address in the list."
      : "Scan to join, from a phone on the same Wi-Fi.";
  showQr();
}

select.addEventListener("change", () => {
  showQr();
  select.blur(); // so the movement keys work again
});

const connection = connect("/ws/dm", {
  onStatus(online) {
    status.textContent = online ? "Connected" : "Reconnecting…";
    status.classList.toggle("online", online);
    document.body.classList.toggle("offline", !online);
    if (online) loadUrls(); // the Wi-Fi address may have changed
  },
  onMessage(message) {
    if (message.type !== "state") return;
    latestState = message;
    board.update(message);
    players.textContent = message.players;
    renderTokens(message.tokens);
  },
});

canvas.addEventListener("click", (event) => {
  if (!latestState) return;
  const cell = board.cellFromEvent(event);
  if (!cell) return;

  if (selectedTokenId) {
    connection.send({
      type: "move_token",
      token_id: selectedTokenId,
      x: cell.x,
      y: cell.y,
    });
    selectedTokenId = null;
    borderHelp.textContent = "Click a border to place or erase a feature.";
    return;
  }

  const clickedToken = latestState.tokens.find(
    (token) => token.x === cell.x && token.y === cell.y,
  );
  if (clickedToken) {
    selectedTokenId = clickedToken.id;
    borderHelp.textContent = `Selected ${clickedToken.name}: click a square to move it.`;
    renderTokens(latestState.tokens);
    return;
  }

  const border = board.borderFromEvent(event);
  if (border) {
    connection.send({
      type: "set_border",
      side: border.side,
      x: border.x,
      y: border.y,
      kind: borderTool,
    });
  }
});

bindControls(connection.send);
