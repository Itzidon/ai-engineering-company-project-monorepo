"""Sesiones de conversación del agente de Brasaland."""

from dataclasses import dataclass, field
from uuid import uuid4

from services.agent.chat_contract import (
    ChatSession,
    ChatMessage,
)


@dataclass
class Conversation:
    session: ChatSession
    messages: list[ChatMessage] = field(default_factory=list)

    def add_message(self, role, content, status="completed"):
        message = ChatMessage(
            message_id=f"msg_{uuid4().hex}",
            role=role,
            content=content,
            status=status,
        )
        self.messages.append(message)
        return message

    def snapshot(self):
        return {
            "event": "session_snapshot",
            "data": {
                "session_id": self.session.session_id,
                "messages": [
                    message.model_dump(mode="json")
                    for message in self.messages
                ],
            },
        }


class ChatSessionStore:

    def __init__(self):
        self._sessions = {}

    def create(self, user_id: str, location_id: str):
        session = ChatSession(
            session_id=f"chat_{uuid4().hex}",
            user_id=user_id,
            location_id=location_id,
        )

        conversation = Conversation(session=session)
        self._sessions[session.session_id] = conversation

        return conversation

    def get(self, session_id: str, user_id: str):
        conversation = self._sessions.get(session_id)

        if (
            conversation is None
            or conversation.session.user_id != user_id
        ):
            raise PermissionError("Conversación no disponible")

        if conversation.session.status == "closed":
            raise PermissionError("Conversación cerrada")

        return conversation

    def close(self, session_id: str, user_id: str):
        conversation = self.get(session_id, user_id)
        conversation.session.status = "closed"


sessions = ChatSessionStore()
