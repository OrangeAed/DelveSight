import { createBoard } from "./board.js";
import { connect } from "./connection.js";
import { bindControls } from "./controls.js";

const board = createBoard(document.querySelector("#board"));
const status = document.querySelector("#status");
const toast = document.querySelector("#toast");
let toastTimer = null;

const connection = connect("/ws/player", {
  onStatus(online) {
    status.textContent = online ? "Connected" : "Reconnecting…";
    status.classList.toggle("online", online);
    document.body.classList.toggle("offline", !online);
  },
  onMessage(message) {
    if (message.type === "state") board.update(message);
    if (message.type === "blocked") {
      toast.textContent = message.message;
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => (toast.textContent = ""), 1500);
    }
  },
});

bindControls(connection.send);
