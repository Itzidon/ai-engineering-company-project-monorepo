"""Endpoint del agente de soporte de Brasaland."""

import logging

from fastapi import APIRouter, HTTPException, Header, Depends
from pydantic import BaseModel, Field
from typing import Literal
from services.ai_input_validation import SafeQuestion
from services.ai_guardrails import enforce_ai_policy
from services.ai_rate_limit import agent_limiter
from services.agent.chat_socket import router as chat_router
from services.api.auth.security import get_current_user
from services.agent.memory.store import MemoryStore
from services.agent.harness import run_guarded_turn

from services.agent.auth_context import backend_token
from services.agent.tracing import run_agent

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
)


class AgentRequest(BaseModel):
    question: SafeQuestion
    memory_enabled: bool = False
    language: Literal["es", "en"] = "es"
    conversation_id: str | None = Field(
        default=None, min_length=1, max_length=64,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$",
    )


class AgentResponse(BaseModel):
    run_id: str
    answer: str
    status: str


@router.post("/query", response_model=AgentResponse)
def agent_query(
    request: AgentRequest,
    authorization: str | None = Header(default=None),
):
    agent_limiter.check()
    enforce_ai_policy(request.question)

    token = None

    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer" and value:
            token = value

    owner = None

    if request.memory_enabled:
        if not token:
            raise HTTPException(
                status_code=401,
                detail="Autenticacion requerida para memoria"
            )

        user = get_current_user(token)

        if user["role"] not in ("admin", "manager"):
            raise HTTPException(
                status_code=403,
                detail="Memoria reservada a gerentes"
            )

        if request.conversation_id is None:
            raise HTTPException(
                status_code=422,
                detail="conversation_id requerido para memoria",
            )
        owner = f"manager:{user['id']}"

    marker = backend_token.set(token)

    try:
        store = (
            MemoryStore(conversation_id=request.conversation_id)
            if owner is not None else None
        )
        result = run_guarded_turn(
            request.question,
            run_agent,
            store=store,
            owner=owner,
            language=request.language,
        )

        return AgentResponse(
            run_id=result["run_id"],
            answer=result["answer"],
            status=result["status"],
        )

    except Exception as exc:
        logger.error(
            "Agent execution failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="No se pudo completar la consulta del agente.",
        ) from exc

    finally:
        backend_token.reset(marker)


@router.get("/guardrails/summary")
def security_summary(user=Depends(get_current_user)):
    from services.agent.guardrails import guardrail_summary

    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Resumen reservado a administradores",
        )

    return {"guardrails": guardrail_summary()}


router.include_router(chat_router)
