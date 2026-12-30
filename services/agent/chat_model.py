"""Streaming asíncrono del modelo RAG de Brasaland."""

import os

from openai import AsyncOpenAI

from data.pipelines.rag import generation_parameters
from services.rag_content_policy import safe_context
from services.agent.guardrails import SYSTEM_PROMPT


async def stream_model(question, context):

    context = safe_context(context)
    if not context:
        return

    async with AsyncOpenAI(
        api_key=os.environ["RAG_API_KEY"],
        base_url=os.environ["RAG_BASE_URL"],
        timeout=60.0,
        max_retries=0,
    ) as client:

        parameters = generation_parameters(
            question,
            context,
            agent_system_prompt=SYSTEM_PROMPT,
        )

        stream = await client.chat.completions.create(
            **parameters,
            stream=True,
        )

        try:
            async for chunk in stream:
                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content

                if content:
                    yield content

        finally:
            await stream.close()
