// A WebSocket that reconnects by itself, including after a phone has been locked.

const PING_EVERY = 2000; // ms
const GIVE_UP_AFTER = 6000; // ms of silence before we assume the link is dead

export function connect(path, { onMessage, onStatus }) {
  let socket = null;
  let retryTimer = null;
  let lastHeard = 0;

  function open() {
    clearTimeout(retryTimer);
    lastHeard = Date.now();
    socket = new WebSocket(`ws://${location.host}${path}`);
    socket.onopen = () => {
      lastHeard = Date.now();
      onStatus(true);
    };
    socket.onmessage = (event) => {
      lastHeard = Date.now();
      const message = JSON.parse(event.data);
      if (message.type !== "pong") onMessage(message);
    };
    socket.onclose = () => {
      socket = null;
      onStatus(false);
      retryTimer = setTimeout(open, 1000);
    };
  }

  // Throw away the current socket and start a new one. A sleeping phone can be
  // left with a socket that looks open but is dead, so we don't wait for it.
  function restart() {
    if (socket) {
      socket.onopen = socket.onmessage = socket.onclose = null;
      socket.close();
      socket = null;
      onStatus(false);
    }
    open();
  }

  function send(message) {
    if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify(message));
  }

  setInterval(() => {
    if (!socket) return; // a retry is already scheduled
    if (Date.now() - lastHeard > GIVE_UP_AFTER) restart();
    else send({ type: "ping" });
  }, PING_EVERY);

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) restart();
  });
  window.addEventListener("online", restart);

  open();
  return { send };
}
