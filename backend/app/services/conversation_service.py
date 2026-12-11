"""Conversation persistence service backed by SQLite via SQLAlchemy."""

import json
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.conversation import ChatMessageRecord, Conversation
from app.schemas.chat import ConversationHistoryResponse, ConversationMessageItem
from app.schemas.common import CollectedInformation
from app.schemas.planning import PreparationRoadmap


class ConversationNotFoundError(Exception):
    """Raised when a requested conversation ID does not exist for the user."""

    def __init__(self, conversation_id: str) -> None:
        super().__init__(f"Conversation '{conversation_id}' was not found.")
        self.conversation_id = conversation_id


class ConversationService:
    """Manages user-scoped conversation threads, collected context, and message history."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_conversation(
        self,
        *,
        user_id: str,
        title: str = "Placement Preparation Session",
    ) -> Conversation:
        """Create and persist a new conversation scoped to user_id."""
        conversation = Conversation(
            id=str(uuid4()),
            user_id=user_id,
            title=title[:200],
            collected_info_json=json.dumps(CollectedInformation().model_dump()),
        )
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def get_conversation(
        self,
        conversation_id: str,
        *,
        user_id: str | None = None,
    ) -> Conversation:
        """Fetch an existing conversation scoped to user_id when provided."""
        query = self.db.query(Conversation).filter(Conversation.id == conversation_id)
        if user_id is not None:
            query = query.filter(Conversation.user_id == user_id)
        conversation = query.first()
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        return conversation

    def parse_collected_info(self, conversation: Conversation) -> CollectedInformation:
        """Deserialize collected student context safely."""
        try:
            raw = json.loads(conversation.collected_info_json or "{}")
            return CollectedInformation.model_validate(raw)
        except Exception:
            return CollectedInformation()

    def parse_latest_roadmap(self, conversation: Conversation) -> PreparationRoadmap | None:
        """Deserialize the latest generated roadmap if present."""
        if not conversation.latest_roadmap_json:
            return None
        try:
            raw = json.loads(conversation.latest_roadmap_json)
            return PreparationRoadmap.model_validate(raw)
        except Exception:
            return None

    def get_history_for_agent(self, conversation: Conversation) -> list[dict[str, str]]:
        """Return simplified role/content turns for prompt context."""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in conversation.messages
        ]

    def save_turn(
        self,
        *,
        conversation: Conversation,
        user_message: str,
        assistant_message: str,
        intent: str,
        requires_clarification: bool,
        collected_info: CollectedInformation,
        suggested_actions: list[str],
        roadmap: PreparationRoadmap | None,
    ) -> None:
        """Persist user and assistant messages and update conversation context."""
        if len(conversation.messages) == 0:
            conversation.title = user_message.strip()[:80] or conversation.title

        user_record = ChatMessageRecord(
            id=str(uuid4()),
            conversation_id=conversation.id,
            role="user",
            content=user_message,
            intent=None,
            requires_clarification=False,
            suggested_actions_json="[]",
            roadmap_json=None,
        )
        assistant_record = ChatMessageRecord(
            id=str(uuid4()),
            conversation_id=conversation.id,
            role="assistant",
            content=assistant_message,
            intent=intent,
            requires_clarification=requires_clarification,
            suggested_actions_json=json.dumps(suggested_actions),
            roadmap_json=roadmap.model_dump_json() if roadmap else None,
        )

        conversation.collected_info_json = collected_info.model_dump_json()
        if roadmap is not None:
            conversation.latest_roadmap_json = roadmap.model_dump_json()

        self.db.add(user_record)
        self.db.add(assistant_record)
        self.db.commit()
        self.db.refresh(conversation)

    def get_conversation_history_response(
        self,
        conversation_id: str,
        *,
        user_id: str | None = None,
    ) -> ConversationHistoryResponse:
        """Serialize a full conversation history response."""
        conversation = self.get_conversation(conversation_id, user_id=user_id)
        collected_info = self.parse_collected_info(conversation)
        latest_roadmap = self.parse_latest_roadmap(conversation)

        items: list[ConversationMessageItem] = []
        for msg in conversation.messages:
            try:
                actions = json.loads(msg.suggested_actions_json or "[]")
            except Exception:
                actions = []

            roadmap_obj = None
            if msg.roadmap_json:
                try:
                    roadmap_obj = PreparationRoadmap.model_validate_json(msg.roadmap_json)
                except Exception:
                    roadmap_obj = None

            items.append(
                ConversationMessageItem(
                    id=msg.id,
                    role="assistant" if msg.role == "assistant" else "user",
                    content=msg.content,
                    intent=msg.intent,
                    requires_clarification=msg.requires_clarification,
                    suggested_actions=actions if isinstance(actions, list) else [],
                    roadmap=roadmap_obj,
                    created_at=msg.created_at,
                )
            )

        return ConversationHistoryResponse(
            conversation_id=conversation.id,
            title=conversation.title,
            collected_information=collected_info,
            latest_roadmap=latest_roadmap,
            messages=items,
        )
