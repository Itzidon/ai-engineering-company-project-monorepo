"""Endpoint de consulta RAG de Brasaland."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.ai_input_validation import SafeQuestion
from services.ai_guardrails import enforce_ai_policy

from data.pipelines.rag import query

router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge"],
)


class KnowledgeRequest(BaseModel):
    question: SafeQuestion


class KnowledgeResponse(BaseModel):
    answer: str


@router.post("/query", response_model=KnowledgeResponse)
def knowledge_query(body: KnowledgeRequest):
    enforce_ai_policy(body.question)
    question = body.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="La pregunta no puede estar vacia",
        )

    try:
        answer = query(question)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Servicio de conocimiento no disponible",
        ) from exc

    return KnowledgeResponse(answer=answer)
