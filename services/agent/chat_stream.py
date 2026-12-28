"""Streaming del agente existente de Brasaland."""

from contextlib import aclosing
from services.agent.chat_followup import search_text

from langgraph.config import get_stream_writer

from services.agent.chat_numbers import NUMBER, validated_chunk
from services.agent.graph import build_graph
from services.agent.chat_model import stream_model
from services.agent.auth_context import backend_token
from services.agent.routing import rag_question
from services.agent.chat_generation import GenerationManager
from data.pipelines.rag import NO_CONTEXT


async def streaming_node(state):
    writer = get_stream_writer()

    question = state["question"]
    previous_topic = state.get("search_query")

    if previous_topic and previous_topic != question:
        question = (
            f"Tema de la consulta anterior: {previous_topic}\n"
            f"Petición actual del usuario: {question}\n"
            "Responde a la petición actual utilizando únicamente "
            "los documentos recuperados. Usa viñetas sin numerar."
        )

    if state.get("pending_sources"):
        question = rag_question(question)

    context = state.get("context", [])

    if not context:
        return {"answer": NO_CONTEXT}

    answer = ""
    pending = ""
    allowed = set(NUMBER.findall(
        " ".join(item["text"] for item in context)
    ))

    async with aclosing(stream_model(question, context)) as stream:
        async for chunk in stream:
            answer += chunk

            result = validated_chunk(pending, chunk, allowed)

            if result is None:
                return {"answer": NO_CONTEXT}

            ready, pending = result

            if ready and not state.get("pending_sources"):
                writer({"token": ready})

    if not answer.strip() or validated_chunk(
        pending, "", allowed, final=True
    ) is None:
        return {"answer": NO_CONTEXT}

    return {"answer": answer}


chat_graph = build_graph(
    generation_node=streaming_node
)


async def agent_stream(chat, text, token):
    sid = chat.session.session_id
    marker = backend_token.set(token)

    config = {
        "configurable": {
            "thread_id": sid,
        }
    }

    emitted = ""
    final_answer = ""

    try:
        async with aclosing(
            chat_graph.astream(
                {
                    "question": text,
                    "search_query": search_text(chat.messages, text),
                    "answer": "",
                },
                config=config,
                stream_mode=["custom", "values"],
            )
        ) as events:
            async for mode, data in events:

                if mode == "custom":
                    chunk = data.get("token", "")

                    if chunk:
                        emitted += chunk
                        yield chunk

                elif mode == "values":
                    final_answer = data.get("answer", "")

        if final_answer.startswith(emitted):
            remaining = final_answer[len(emitted):]

            if remaining:
                yield remaining

        elif final_answer:
            from services.agent.chat_broker import broker

            chat.messages[-1].content = final_answer
            await broker.publish(sid, chat.snapshot())

    finally:
        backend_token.reset(marker)


manager = GenerationManager(agent_stream)
