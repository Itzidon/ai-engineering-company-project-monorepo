"""Contrato WebSocket del agente de soporte de Brasaland."""

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChatSession(Contract):
    session_id: str = Field(min_length=1)
    agent_id: Literal["manager_support"] = "manager_support"
    user_id: str = Field(min_length=1)
    location_id: str = Field(min_length=1)
    status: Literal["active", "interrupted", "closed"] = "active"
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ChatMessage(Contract):
    message_id: str
    role: Literal["user", "assistant"]
    content: str
    status: Literal["streaming", "completed", "interrupted", "failed"]


class SessionData(Contract):
    session_id: str = Field(min_length=1)


class UserData(SessionData):
    text: str = Field(min_length=1, max_length=4000)


class InterruptData(SessionData):
    new_input: str = Field(max_length=4000)


class TokenData(SessionData):
    token: str
    sequence: int = Field(ge=0)


class CompletedData(SessionData):
    message_id: str


class InterruptedData(CompletedData):
    status: Literal["interrupted"] = "interrupted"


class SnapshotData(SessionData):
    messages: list[ChatMessage]


class UserMessage(Contract):
    event: Literal["user_message"]
    data: UserData


class InterruptRequested(Contract):
    event: Literal["interrupt_requested"]
    data: InterruptData


class TokenChunk(Contract):
    event: Literal["token_chunk"]
    data: TokenData


class GenerationInterrupted(Contract):
    event: Literal["generation_interrupted"]
    data: InterruptedData


class GenerationCompleted(Contract):
    event: Literal["generation_completed"]
    data: CompletedData


class SessionSnapshot(Contract):
    event: Literal["session_snapshot"]
    data: SnapshotData


ClientEvent = Annotated[
    UserMessage | InterruptRequested,
    Field(discriminator="event"),
]

ServerEvent = Annotated[
    TokenChunk | GenerationInterrupted
    | GenerationCompleted | SessionSnapshot,
    Field(discriminator="event"),
]

client_events = TypeAdapter(ClientEvent)
server_events = TypeAdapter(ServerEvent)
