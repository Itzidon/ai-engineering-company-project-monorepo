"use client";

import { useEffect, useRef, useState } from "react";
import styles from "./chat.module.css";

type Message = {
  message_id: string;
  role: "user" | "assistant";
  content: string;
  status: "streaming" | "completed" | "interrupted" | "failed";
};

const suggestions = [
  "¿Cómo registro el desperdicio al cerrar el turno?",
  "¿Qué categorías de desperdicio existen?",
  "¿Qué indica la guía de alérgenos?",
];


function formatMessage(content: string) {
  return content.split("\n").map((line, index) => {
    const bullet = /^\s*[-*]\s+/.test(line);
    const clean = line.replace(/^\s*[-*]\s+/, "");
    const source = /^(documento fuente|fuente|referencia)/i.test(
      clean.replace(/\*/g, "").trim()
    );

    const display = source
      ? clean.replace(/\bwaste-protocol\b/gi,
          "Protocolo de control de desperdicio")
        .replace(/\bmenu-allergens\b/gi,
          "Guía de alérgenos del menú")
      : clean;

    const parts = display.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g);

    return (
      <div
        key={index}
        style={{
          marginBottom: line.trim() ? "6px" : "10px",
          paddingLeft: bullet ? "16px" : "0",
          position: "relative",
          ...(source ? {
            background: "#f3ebe3",
            borderLeft: "3px solid #a34e28",
            borderRadius: "7px",
            padding: "10px 14px",
            marginTop: "15px",
            fontSize: "13px",
            color: "#654634",
          } : {}),
        }}
      >
        {bullet && (
          <span style={{
            position: "absolute",
            left: 0,
            color: "#984522",
            fontWeight: 700,
          }}>•</span>
        )}

        {parts.map((part, i) => {
          if (part.startsWith("**") && part.endsWith("**")) {
            return (
              <strong key={i} style={{ color: "#58291c" }}>
                {part.slice(2, -2)}
              </strong>
            );
          }

          if (part.startsWith("*") && part.endsWith("*")) {
            return <em key={i}>{part.slice(1, -1)}</em>;
          }

          return <span key={i}>{part}</span>;
        })}
      </div>
    );
  });
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [copied, setCopied] = useState("");

  async function copyAnswer(message: Message) {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(message.message_id);
      setTimeout(() => setCopied(""), 2000);
    } catch {
      setError("Selecciona el texto y pulsa Ctrl+C para copiarlo.");
    }
  }

  const [input, setInput] = useState("");
  const [connected, setConnected] = useState(false);
  const [status, setStatus] = useState("Conectando…");
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);

  const socket = useRef<WebSocket | null>(null);
  const sessionId = useRef("");
  const end = useRef<HTMLDivElement>(null);

  const generating = messages.some(
    (message) => message.status === "streaming"
  );

  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [messages]);

  useEffect(() => {
    let stopped = false;
    let attempts = 0;
    let timer: ReturnType<typeof setTimeout>;
    let current: WebSocket | null = null;

    const controller = new AbortController();

    function retry() {
      if (stopped) return;

      setConnected(false);

      const seconds = Math.min(30, 2 ** attempts);
      attempts += 1;

      setStatus(`Reconectando en ${seconds} s…`);

      clearTimeout(timer);
      timer = setTimeout(connect, seconds * 1000);
    }

    async function connect() {
      if (stopped) return;

      const token = localStorage.getItem("brasaland_token");

      if (!token) {
        setStatus("Sesión requerida");
        setError("Inicia sesión para utilizar el asistente.");
        return;
      }

      try {
        let sid = sessionStorage.getItem("brasaland_chat_id");

        if (!sid) {
          const response = await fetch("/agent/sessions", {
            method: "POST",
            signal: controller.signal,
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
            },
            body: JSON.stringify({
              location_id: "miami",
            }),
          });

          if (response.status === 401) {
            setStatus("Sesión caducada");
            setError("Vuelve a iniciar sesión.");
            return;
          }

          if (!response.ok) {
            throw new Error("No se pudo crear la conversación");
          }

          const session = await response.json();

          if (stopped) return;

          sid = session.session_id as string;
          sessionStorage.setItem("brasaland_chat_id", sid);
        }

        if (stopped) return;

        sessionId.current = sid;

        const protocol =
          window.location.protocol === "https:" ? "wss:" : "ws:";

        const url =
          `${protocol}//${window.location.host}/agent/ws/${sid}`;

        const ws = new WebSocket(url);

        current = ws;
        socket.current = ws;

        let restored = false;

        ws.onopen = () => {
          if (stopped) return;

          ws.send(JSON.stringify({
            event: "auth",
            data: { token },
          }));
        };

        ws.onmessage = (event) => {
          if (stopped || socket.current !== ws) return;

          const frame = JSON.parse(event.data);
          const data = frame.data;

          if (data.session_id !== sessionId.current) return;

          if (frame.event === "session_snapshot") {
            setMessages(data.messages);
            restored = true;
            setConnected(true);
            setError("");
            setStatus(
              attempts > 0
                ? "Conexión restablecida"
                : "Asistente conectado"
            );
            attempts = 0;
            return;
          }

          if (!restored) return;

          if (frame.event === "token_chunk") {
            setMessages((previous) =>
              previous.map((message) =>
                message.status === "streaming"
                  ? {
                      ...message,
                      content: message.content + data.token,
                    }
                  : message
              )
            );
          }

          if (
            frame.event === "generation_completed" ||
            frame.event === "generation_interrupted"
          ) {
            setMessages((previous) =>
              previous.map((message) =>
                message.message_id === data.message_id
                  ? {
                      ...message,
                      status:
                        frame.event === "generation_completed"
                          ? "completed"
                          : "interrupted",
                    }
                  : message
              )
            );
          }
        };

        ws.onclose = (event) => {
          if (stopped || socket.current !== ws) return;

          setConnected(false);

          if (event.code === 1008) {
            setStatus("Sesión no disponible");
            setError(
              "Comprueba tu acceso o inicia una nueva conversación."
            );
            return;
          }

          retry();
        };

        ws.onerror = () => {
          if (!stopped) setConnected(false);
        };
      } catch {
        if (!stopped) retry();
      }
    }

    connect();

    return () => {
      stopped = true;
      controller.abort();
      clearTimeout(timer);
      current?.close();
    };
  }, [version]);

  function send(text: string) {
    const ws = socket.current;
    const value = text.trim();

    if (!value || !connected || ws?.readyState !== WebSocket.OPEN) {
      return;
    }

    ws.send(JSON.stringify({
      event: generating ? "interrupt_requested" : "user_message",
      data: {
        session_id: sessionId.current,
        ...(generating ? { new_input: value } : { text: value }),
      },
    }));

    setInput("");
  }

  function stop() {
    const ws = socket.current;

    if (!connected || ws?.readyState !== WebSocket.OPEN) return;

    ws.send(JSON.stringify({
      event: "interrupt_requested",
      data: {
        session_id: sessionId.current,
        new_input: "",
      },
    }));
  }

  function newChat() {
    sessionStorage.removeItem("brasaland_chat_id");
    setMessages([]);
    setInput("");
    setConnected(false);
    setError("");
    setStatus("Conectando…");
    setVersion((previous) => previous + 1);
  }

  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <div>
          <div className={styles.brand}>BRASALAND</div>

          <h1 className={styles.title}>
            Asistente de operaciones
          </h1>

          <p className={styles.subtitle}>
            <a className={styles.link} href="/incidents">Incidencias</a> · Asistente IA para gerentes
          </p>
        </div>

        <button
          className={styles.secondary}
          onClick={newChat}
          disabled={generating && connected}
        >
          + Nueva conversación
        </button>
      </header>

      <section className={styles.card}>
        <div className={styles.toolbar}>
          <strong>Soporte de operaciones · Miami</strong>

          <span
            role="status"
            className={connected ? styles.online : styles.offline}
          >
            ● {status}
          </span>
        </div>

        <div className={styles.messages} role="log">
          {messages.length === 0 && (
            <div className={styles.welcome}>
              <div className={styles.avatar}>B</div>

              <h2>¿En qué puedo ayudarte?</h2>

              <p>
                Consulta procedimientos internos, incidencias
                e inventario de Brasaland.
              </p>

              <div className={styles.suggestions}>
                {suggestions.map((question) => (
                  <button
                    key={question}
                    className={styles.suggestion}
                    disabled={!connected}
                    onClick={() => send(question)}
                  >
                    {question}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message) => (
            <div
              key={message.message_id}
              className={
                message.role === "user"
                  ? styles.user
                  : styles.assistant
              }
            >
              <div className={styles.label}>
                {message.role === "user"
                  ? "Tú"
                  : "Brasaland IA"}
              </div>

              {message.role === "assistant"
                ? formatMessage(message.content)
                : message.content}

              {message.status === "streaming" && (
                <>
                  {!message.content &&
                    "Consultando la base de conocimiento…"}
                  <span className={styles.cursor} />
                </>
              )}

              {message.status === "failed" && (
                <div role="alert" className={styles.interrupted}>
                  No se pudo completar la respuesta.
                  Vuelve a enviar tu consulta.
                </div>
              )}

              {message.role === "assistant" &&
                message.status === "completed" && (
                <button
                  className={styles.copy}
                  type="button"
                  onClick={() => copyAnswer(message)}
                >
                  {copied === message.message_id
                    ? "Copiado ✓"
                    : "Copiar respuesta"}
                </button>
              )}

              {message.status === "interrupted" && (
                <div className={styles.interrupted}>
                  Respuesta interrumpida
                </div>
              )}
            </div>
          ))}

          <div ref={end} />
        </div>

        <div className={styles.composer}>
          {error && (
            <p role="alert">
              {error} <a href="/login">Iniciar sesión</a>
            </p>
          )}

          {generating && (
            <button
              className={styles.stop}
              onClick={stop}
              disabled={!connected}
            >
              ■ Detener respuesta
            </button>
          )}

          <form
            className={styles.form}
            onSubmit={(event) => {
              event.preventDefault();
              send(input);
            }}
          >
            <input
              className={styles.input}
              aria-label="Escribe tu consulta"
              value={input}
              maxLength={4000}
              onChange={(event) => setInput(event.target.value)}
              placeholder={
                generating
                  ? "Escribe para redirigir la respuesta…"
                  : "Escribe tu consulta…"
              }
            />

            <button
              type="submit"
              className={styles.send}
              disabled={!connected || !input.trim()}
            >
              {generating ? "Redirigir" : "Enviar →"}
            </button>
          </form>
        </div>
      </section>

      <p className={styles.footer}>
        Brasaland · Asistente de inteligencia artificial.
        Verifica la información antes de tomar decisiones operativas.
      </p>
    </main>
  );
}
