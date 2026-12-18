export function subscribe(notify, status, gap) {
  let cursor;
  let delay = 1000;
  let retry;
  let watchdog;
  let active;
  let stopped = false;

  const seen = new Set();

  function consume(frame) {
    const fields = Object.fromEntries(
      frame.split(/\r?\n/).map(line => {
        const i = line.indexOf(":");
        return [
          line.slice(0, i),
          line.slice(i + 1).trimStart()
        ];
      })
    );

    if (fields.event === "replay_gap") {
      gap();
    }

    if (fields.event === "rfp_ticket_created") {
      const ticket = JSON.parse(fields.data);

      if (ticket.ticket_id && !seen.has(ticket.ticket_id)) {
        notify(ticket);
        seen.add(ticket.ticket_id);

        if (seen.size > 512) {
          seen.delete(seen.values().next().value);
        }
      }
    }

    if (fields.id) {
      cursor = fields.id;
    }
  }

  async function connect() {
    if (stopped) return;

    const token = localStorage.getItem("brasaland_token");

    if (!token) {
      status("Inicia sesión para recibir avisos.");
      return;
    }

    const headers = {
      Authorization: "Bearer " + token,
      Accept: "text/event-stream"
    };

    if (cursor) {
      headers["Last-Event-ID"] = cursor;
    }

    active = new AbortController();

    const arm = () => {
      clearTimeout(watchdog);
      watchdog = setTimeout(() => active.abort(), 40000);
    };

    arm();

    const start = Date.now();

    try {
      const res = await fetch("/api/rfps/events", {
        headers,
        signal: active.signal,
        cache: "no-store"
      });

      if (res.status === 401 || res.status === 403) {
        status("Sesión no válida. Vuelve a iniciar sesión.");
        return;
      }

      if (
        !res.ok ||
        !res.headers.get("content-type")?.startsWith("text/event-stream")
      ) {
        throw new Error("Conexión SSE no disponible");
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();

      let pending = "";

      status("Avisos RFP en directo");

      while (!stopped) {
        const { value, done } = await reader.read();

        if (done || stopped) break;

        arm();

        pending += decoder.decode(value, { stream: true });

        const frames = pending.split(/\r?\n\r?\n/);

        pending = frames.pop();

        frames.forEach(consume);

        if (Date.now() - start > 10000) {
          delay = 1000;
        }
      }
    } catch {
      active.abort();
    } finally {
      clearTimeout(watchdog);
    }

    if (!stopped) {
      status(
        "Conexión interrumpida. Reintentando en " +
        delay / 1000 +
        " s…"
      );

      retry = setTimeout(connect, delay);
      delay = Math.min(30000, delay * 2);
    }
  }

  connect();

  return () => {
    stopped = true;
    active?.abort();
    clearTimeout(watchdog);
    clearTimeout(retry);
  };
}
