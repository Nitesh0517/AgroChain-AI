"""Multilingual Gemini AI Farmer Assistant router."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import get_current_user
from app.models.models import ChatConversation, ChatMessage, User
from app.schemas.schemas import ChatMessageOut, ChatRequest, ChatResponse
from app.services.assistant_service import generate_assistant_reply

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])
_limiter = SlidingWindowRateLimiter(max_requests=settings.ASSISTANT_RATE_LIMIT_PER_MIN, window_seconds=60)


@router.post("/chat", response_model=ChatResponse)
def chat_with_assistant(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _limiter.check(f"assistant:{current_user.id}")

    conversation = None
    if payload.conversation_id:
        conversation = (
            db.query(ChatConversation)
            .filter(
                ChatConversation.id == payload.conversation_id,
                ChatConversation.user_id == current_user.id,
            )
            .first()
        )
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = payload.message.strip()[:60] + ("..." if len(payload.message.strip()) > 60 else "")
        conversation = ChatConversation(
            user_id=current_user.id,
            title=title or "Farm Advisory",
            language=payload.language,
        )
        db.add(conversation)
        db.flush()

    prev_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(6)
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in reversed(prev_msgs)]

    user_msg = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content=payload.message.strip(),
        language=payload.language,
        source_mode="USER",
    )
    db.add(user_msg)
    db.flush()

    reply = generate_assistant_reply(
        db=db,
        user=current_user,
        message=payload.message.strip(),
        language=payload.language,
        selected_crop=payload.selected_crop,
        history=history,
    )

    assistant_msg = ChatMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=reply["content"],
        language=payload.language,
        source_mode=reply["source_mode"],
        context_snapshot=reply["context_used"],
    )
    conversation.updated_at = datetime.now(timezone.utc)
    conversation.language = payload.language
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return ChatResponse(
        conversation_id=conversation.id,
        user_message=ChatMessageOut.model_validate(user_msg),
        assistant_message=ChatMessageOut.model_validate(assistant_msg),
        source_mode=reply["source_mode"],
        context_used=reply["context_used"],
    )


@router.get("/history")
def get_chat_history(
    conversation_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversations = (
        db.query(ChatConversation)
        .filter(ChatConversation.user_id == current_user.id)
        .order_by(ChatConversation.updated_at.desc())
        .limit(20)
        .all()
    )
    active_messages = []
    target_id = conversation_id or (conversations[0].id if conversations else None)
    if target_id:
        active_conv = next((c for c in conversations if c.id == target_id), None)
        if active_conv:
            msgs = (
                db.query(ChatMessage)
                .filter(ChatMessage.conversation_id == active_conv.id)
                .order_by(ChatMessage.created_at.asc())
                .all()
            )
            active_messages = [ChatMessageOut.model_validate(m).model_dump() for m in msgs]

    return {
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "conversations": [
            {
                "id": c.id,
                "title": c.title,
                "language": c.language,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in conversations
        ],
        "active_conversation_id": target_id,
        "messages": active_messages,
    }
