import test from "node:test";
import assert from "node:assert/strict";
import { subscribe } from "../uis/backoffice/app/rfps/events.mjs";

const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

function frame(id) {
  return (
    "id: " + id + "\n" +
    "event: rfp_ticket_created\n" +
    "data: " + JSON.stringify({
      ticket_id: id,
      rfp_id: "rfp_0088",
      client_name: "Andes Tech Solutions",
      location: "Medellín",
      service_type: "recurring_catering",
      status: "analyzing",
      created_at: "2026-07-24T14:32:00Z"
    }) + "\n\n"
  );
}

function streamResponse(content) {
  const bytes = new TextEncoder().encode(content);

  return new Response(
    new ReadableStream({
      start(controller) {
        for (const byte of bytes) {
          controller.enqueue(Uint8Array.of(byte));
        }
        controller.close();
      }
    }),
    {
      status: 200,
      headers: {
        "Content-Type": "text/event-stream"
      }
    }
  );
}

test("JWT authentication using fetch", async () => {
  global.localStorage = {
    getItem: () => "sample-token"
  };

  let headers;

  global.fetch = async (url, options) => {
    headers = options.headers;
    return streamResponse(frame("ticket_1"));
  };

  const stop = subscribe(
    () => {},
    () => {},
    () => {}
  );

  try {
    await wait(100);

    assert.equal(
      headers.Authorization,
      "Bearer sample-token"
    );

    assert.equal(headers.Accept, "text/event-stream");
  } finally {
    stop();
  }
});

test("SSE payload and fragmented UTF-8 data", async () => {
  global.localStorage = {
    getItem: () => "sample-token"
  };

  const received = [];

  global.fetch = async () => streamResponse(frame("ticket_1"));

  const stop = subscribe(
    ticket => received.push(ticket),
    () => {},
    () => {}
  );

  try {
    await wait(100);

    assert.equal(received.length, 1);
    assert.equal(received[0].location, "Medellín");
    assert.equal(received[0].status, "analyzing");
    assert.equal(received[0].client_name, "Andes Tech Solutions");
  } finally {
    stop();
  }
});

test("Duplicate notifications are ignored", async () => {
  global.localStorage = {
    getItem: () => "sample-token"
  };

  const received = [];

  global.fetch = async () =>
    streamResponse(
      frame("ticket_1") +
      frame("ticket_1") +
      frame("ticket_2")
    );

  const stop = subscribe(
    ticket => received.push(ticket),
    () => {},
    () => {}
  );

  try {
    await wait(100);

    assert.deepEqual(
      received.map(t => t.ticket_id),
      ["ticket_1", "ticket_2"]
    );
  } finally {
    stop();
  }
});

test("Automatic reconnection, backoff and replay", async () => {
  global.localStorage = {
    getItem: () => "sample-token"
  };

  const requests = [];
  const received = [];
  const states = [];

  global.fetch = async (url, options) => {
    requests.push(options.headers);

    if (requests.length === 2) {
      throw new Error("Network disconnected");
    }

    if (requests.length === 3) {
      return streamResponse(
        frame("ticket_1") + frame("ticket_2")
      );
    }

    return streamResponse(frame("ticket_1"));
  };

  const stop = subscribe(
    ticket => received.push(ticket),
    state => states.push(state),
    () => {}
  );

  try {
    for (let i = 0; i < 120 && received.length < 2; i++) {
      await wait(50);
    }

    assert.ok(requests.length >= 3);

    assert.equal(
      requests[2]["Last-Event-ID"],
      "ticket_1"
    );

    assert.deepEqual(
      received.map(t => t.ticket_id),
      ["ticket_1", "ticket_2"]
    );

    assert.ok(states.some(s => s.includes("en 1 s")));
    assert.ok(states.some(s => s.includes("en 2 s")));
  } finally {
    stop();
  }
});

test("Unauthorized connections are rejected", async () => {
  global.localStorage = {
    getItem: () => "expired-token"
  };

  const states = [];
  const received = [];

  global.fetch = async () =>
    new Response(null, { status: 401 });

  const stop = subscribe(
    ticket => received.push(ticket),
    state => states.push(state),
    () => {}
  );

  try {
    await wait(100);

    assert.equal(received.length, 0);
    assert.ok(states.some(s => s.includes("Sesión no válida")));
  } finally {
    stop();
  }
});

test("Replay gap triggers recovery", async () => {
  global.localStorage = {
    getItem: () => "sample-token"
  };

  let recovery = 0;

  global.fetch = async () =>
    streamResponse(
      "id: reset123\nevent: replay_gap\ndata: {}\n\n"
    );

  const stop = subscribe(
    () => {},
    () => {},
    () => recovery++
  );

  try {
    await wait(100);
    assert.equal(recovery, 1);
  } finally {
    stop();
  }
});

test("Offline y recuperación con el mismo cursor", async () => {
  global.window = new EventTarget();

  global.localStorage = {
    getItem: () => "sample-token"
  };

  const states = [];
  const ids = [];
  const requests = [];

  let feed;

  global.fetch = async (_, options) => {
    requests.push(options);

    return new Response(new ReadableStream({
      start(c) {
        feed = id => c.enqueue(
          new TextEncoder().encode(frame(id))
        );

        options.signal.addEventListener(
          "abort",
          () => c.close()
        );
      }
    }), {
      headers: {
        "Content-Type": "text/event-stream"
      }
    });
  };

  const stop = subscribe(
    t => ids.push(t.ticket_id),
    s => states.push(s),
    () => {}
  );

  try {
    feed("a");

    await wait(30);

    window.dispatchEvent(new Event("offline"));

    assert.match(states.at(-1), /Sin conexión/);
    assert.ok(requests[0].signal.aborted);

    window.dispatchEvent(new Event("online"));

    await wait(30);

    assert.match(states.at(-1), /Reconectando/);

    assert.equal(
      requests[1].headers["Last-Event-ID"],
      "a"
    );

    feed("a");
    feed("b");

    await wait(30);

    assert.match(states.at(-1), /restablecida/);
    assert.deepEqual(ids, ["a", "b"]);

  } finally {
    stop();
    delete global.window;
  }
});
