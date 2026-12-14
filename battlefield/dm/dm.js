import { createBoard } from "/static/board.js";
import { connect } from "/static/connection.js";
import { bindControls } from "/static/controls.js";

const board = createBoard(document.querySelector("#board"));
const status = document.querySelector("#status");
const players = document.querySelector("#players");
const qr = document.querySelector("#qr");
const select = document.querySelector("#url");
const help = document.querySelector("#join-help");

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
    board.update(message);
    players.textContent = message.players;
  },
});

bindControls(connection.send);
