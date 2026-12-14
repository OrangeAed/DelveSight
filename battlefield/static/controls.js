// Movement controls: on-screen buttons and keyboard.

const KEYS = {
  KeyW: ["move", "forward"],
  ArrowUp: ["move", "forward"],
  KeyS: ["move", "back"],
  ArrowDown: ["move", "back"],
  KeyA: ["move", "left"],
  KeyD: ["move", "right"],
  KeyQ: ["turn", "left"],
  ArrowLeft: ["turn", "left"],
  KeyE: ["turn", "right"],
  ArrowRight: ["turn", "right"],
};

export function bindControls(send) {
  for (const button of document.querySelectorAll("button[data-type]")) {
    button.addEventListener("click", () => {
      send({ type: button.dataset.type, direction: button.dataset.direction });
    });
  }

  window.addEventListener("keydown", (event) => {
    const command = KEYS[event.code];
    if (!command || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.target.matches("select, input, textarea")) return;
    event.preventDefault();
    if (event.repeat) return; // one press, one square
    send({ type: command[0], direction: command[1] });
  });
}
