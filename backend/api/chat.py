from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.app_state import answering_engine, conv_repo
from backend.core.ollama_client import OllamaError

router = APIRouter(prefix="/api/chat", tags=["Chat"])


class ConversationCreate(BaseModel):
    title: str = "New Chat"
    collection_id: Optional[str] = None


class ConversationRename(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)


class AskRequest(BaseModel):
    conversation_id: Optional[str] = None
    question: str = Field(..., min_length=1)
    collection_ids: Optional[List[str]] = None
    model: Optional[str] = None
    answer_style: str = "detailed"
    strict_mode: bool = True
    temperature: Optional[float] = None
    top_k: Optional[int] = None


@router.get("/conversations")
def list_conversations():
    return {"conversations": conv_repo.list_conversations()}


@router.post("/conversations")
def create_conversation(payload: ConversationCreate):
    conv = conv_repo.create_conversation(title=payload.title, collection_id=payload.collection_id)
    return {"conversation": conv}


@router.get("/conversations/{conversation_id}")
def get_conversation_detail(conversation_id: str):
    conv = conv_repo.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = conv_repo.get_messages(conversation_id)
    return {"conversation": conv, "messages": messages}


@router.patch("/conversations/{conversation_id}")
def rename_conversation(conversation_id: str, payload: ConversationRename):
    updated = conv_repo.rename_conversation(conversation_id, payload.title)
    if not updated:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"conversation": updated}


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    deleted = conv_repo.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True}


@router.post("/conversations/{conversation_id}/clear")
def clear_conversation(conversation_id: str):
    if not conv_repo.get_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    conv_repo.clear_messages(conversation_id)
    return {"cleared": True}


@router.post("/ask")
async def ask_question(payload: AskRequest):
    conv_id = payload.conversation_id
    if not conv_id:
        title = payload.question.strip()[:48] + ("..." if len(payload.question.strip()) > 48 else "")
        col_id = payload.collection_ids[0] if payload.collection_ids and len(payload.collection_ids) == 1 else None
        conv = conv_repo.create_conversation(title=title, collection_id=col_id)
        conv_id = conv["id"]
    elif not conv_repo.get_conversation(conv_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")

    user_msg = conv_repo.add_message(
        conversation_id=conv_id,
        role="user",
        content=payload.question,
        answer_style=payload.answer_style,
        strict_mode=payload.strict_mode,
    )

    try:
        result = await answering_engine.answer_question(
            question=payload.question,
            model=payload.model,
            collection_ids=payload.collection_ids,
            answer_style=payload.answer_style,
            strict_mode=payload.strict_mode,
            temperature=payload.temperature,
            top_k=payload.top_k,
        )
    except OllamaError as oe:
        raise HTTPException(status_code=503, detail=str(oe))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Answering engine error: {exc}")

    assistant_msg = conv_repo.add_message(
        conversation_id=conv_id,
        role="assistant",
        content=result["answer"],
        sources=result["sources"],
        answer_style=payload.answer_style,
        strict_mode=payload.strict_mode,
    )

    return {
        "conversation_id": conv_id,
        "user_message": user_msg,
        "assistant_message": assistant_msg,
        "grounded": result["grounded"],
        "insufficient_evidence": result["insufficient_evidence"],
        "model_used": result["model_used"],
    }
