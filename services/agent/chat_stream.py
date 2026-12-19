"""Streaming del agente existente de Brasaland."""

import re
from contextlib import aclosing

from langgraph.config import get_stream_writer

from services.agent.graph import build_graph
from services.agent.chat_model import stream_model
from services.agent.auth_context import backend_token
from services.agent.routing import rag_question
from services.agent.chat_generation import GenerationManager
from data.pipelines.rag import NO_CONTEXT


async def streaming_node(state):
    writer = get_stream_writer()

    question = state["question"]

    if state.get("pending_sources"):
        question = rag_question(question)

    context = state.get("context", [])

    if not context:
        return {"answer": NO_CONTEXT}

    answer = ""
    numeric_pending = False

    async with aclosing(
        stream_model(question, context)
    ) as stream:
        async for chunk in stream:
            answer += chunk

            if re.search(r"\d", chunk):
                numeric_pending = True

            if not numeric_pending and not state.get("pending_sources"):
                writer({"token": chunk})

    numbers = r"\d+(?:[.,]\d+)*"

    source_numbers = set(
        re.findall(
            numbers,
            " ".join(item["text"] for item in context),
        )
    )

    answer_numbers = set(re.findall(numbers, answer))

    if not answer.strip() or not answer_numbers.issubset(source_numbers):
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
                {"question": text, "answer": ""},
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
