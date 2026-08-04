(() => {
  const emailField = document.querySelector("#email");
  const passwordField = document.querySelector("#password");
  document.querySelectorAll("[data-demo-email]").forEach((button) => {
    button.addEventListener("click", () => {
      if (emailField) emailField.value = button.dataset.demoEmail;
      if (passwordField) passwordField.value = "Demo123!";
      emailField?.focus();
    });
  });

  const token = document.body.dataset.wsToken;
  if (!token) return;

  const liveRegion = document.querySelector("#realtime-status");
  const retryDelays = [1000, 2000, 5000, 10000];
  let retryIndex = 0;

  const formatStatus = (value) => value.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());

  const connect = () => {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${protocol}://${window.location.host}/ws/tickets?token=${encodeURIComponent(token)}`);

    socket.addEventListener("open", () => { retryIndex = 0; });
    socket.addEventListener("message", (message) => {
      const event = JSON.parse(message.data);
      const row = document.querySelector(`[data-ticket-id="${event.ticket_id}"]`);
      const status = row?.querySelector("[data-ticket-status]");
      if (status) {
        status.textContent = formatStatus(event.status);
        status.className = `chip chip--status-${event.status}`;
        row.classList.remove("is-realtime-updated");
        requestAnimationFrame(() => row.classList.add("is-realtime-updated"));
      }
      if (liveRegion) liveRegion.textContent = `Request ${event.ticket_id} updated to ${formatStatus(event.status)}.`;
    });
    socket.addEventListener("close", () => {
      const delay = retryDelays[Math.min(retryIndex, retryDelays.length - 1)];
      retryIndex += 1;
      window.setTimeout(connect, delay);
    });
  };

  connect();
})();
