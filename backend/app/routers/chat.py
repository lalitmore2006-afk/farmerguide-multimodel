"""
AgriMind AI — Chat Router
Handles chatbot sessions and message routing through the orchestrator.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, ChatSession, ChatMessage, DiseaseScan, Farm, FarmCrop
from app.schemas import (
    ChatMessageCreate, ChatMessageResponse, ChatSessionResponse, MessageResponse
)
from app.utils.auth import get_current_user
from app.utils.rate_limit import chat_limiter, enforce
from app.ml.orchestrator import orchestrator

router = APIRouter(prefix="/chat", tags=["AI Chatbot"])


@router.get("/sessions", response_model=list[ChatSessionResponse])
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all chat sessions for the current user."""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).all()
    
    result = []
    for s in sessions:
        msg_count = db.query(ChatMessage).filter(ChatMessage.session_id == s.id).count()
        data = ChatSessionResponse.model_validate(s)
        data.message_count = msg_count
        result.append(data)
    return result


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new chat session."""
    session = ChatSession(user_id=current_user.id, title="New Conversation")
    db.add(session)
    db.commit()
    db.refresh(session)
    data = ChatSessionResponse.model_validate(session)
    data.message_count = 0
    return data


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageResponse])
def get_session_messages(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all messages in a chat session."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).all()
    return [ChatMessageResponse.model_validate(m) for m in messages]


@router.post("/message", response_model=ChatMessageResponse)
def send_message(
    data: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send a message to the AI chatbot.
    Gathers context (recent history, the user's farm with recorded values only, its active crop,
    and a linked leaf scan), saves the user message, runs the orchestrator (LLM tool-calling agent,
    or the rule-based handlers when no LLM is available) and stores the assistant reply.

    The orchestrator can run for up to LLM_AGENT_TIME_BUDGET_SECONDS, so no database connection is
    held while it runs: the context is copied into plain values and the user message is committed
    first (it stays saved if the orchestrator fails); the reply is stored in a second, short transaction.
    """
    enforce(chat_limiter, current_user.id, "You are sending messages too quickly. Please wait a minute and try again.")
    # Only plain values cross the commit below: a commit expires every ORM object
    # (expire_on_commit), and reading an expired attribute would silently reopen a transaction.
    user_id = current_user.id
    # Answer language: the user's saved preference (en | hi | mr), set at registration or in the navbar.
    language = current_user.language_pref or "en"

    # The farm selected in the UI, checked for ownership before anything is written; else the first farm.
    farm_query = db.query(Farm).filter(Farm.owner_id == user_id)
    if data.farm_id:
        farm_rec = farm_query.filter(Farm.id == data.farm_id).first()
        if farm_rec is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found")
    else:
        farm_rec = farm_query.first()

    # ─── 1. Session, context and the user message: one short transaction ───
    if data.session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == data.session_id,
            ChatSession.user_id == user_id
        ).first()
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    else:
        session = ChatSession(user_id=user_id, title="New Conversation")
        db.add(session)
        db.flush()  # assigns session.id; committed together with the user message
    session_id = session.id

    # Recent conversation history (last 10 messages), read before this message is stored
    recent_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(10)
        .all()
    )
    conversation_history = [
        {"role": m.role, "content": m.content}
        for m in reversed(recent_messages)
    ]

    # The farm as context: recorded agronomic values only (no invented defaults, and not the farm's name)
    active_farm = None
    farm_location = None
    if farm_rec:
        # For the live weather/mandi tools only (server side); coordinates never go into the prompt.
        # A selected farm is used as it is (never another farm's location). Without a selection, like the
        # Weather page's default: the first farm with a recorded location, else this farm.
        has_location = farm_rec.location_lat is not None and farm_rec.location_lng is not None
        located = farm_rec if data.farm_id or has_location else (
            db.query(Farm).filter(Farm.owner_id == user_id, Farm.location_lat.isnot(None),
                                  Farm.location_lng.isnot(None)).first() or farm_rec)
        farm_location = {k: v for k, v in {
            "lat": located.location_lat, "lng": located.location_lng,
            "state": located.state, "district": located.district,
        }.items() if v is not None and v != ""}
        recorded = {
            "soil_type": farm_rec.soil_type,
            "area_acres": farm_rec.area_acres,
            "n": farm_rec.nitrogen,
            "p": farm_rec.phosphorus,
            "k": farm_rec.potassium,
            "soil_ph": farm_rec.soil_ph,
            "organic_carbon": farm_rec.organic_carbon,
        }
        active_farm = {k: v for k, v in recorded.items() if v is not None and v != ""}

        # Current crop: the most recent active FarmCrop on this (user-owned) farm, if any
        active_crop = (
            db.query(FarmCrop)
            .filter(FarmCrop.farm_id == farm_rec.id, FarmCrop.status == "active")
            .order_by(FarmCrop.created_at.desc())
            .first()
        )
        if active_crop and active_crop.crop_name:
            active_farm["primary_crop"] = active_crop.crop_name

    # The caller's own scan of the attached image. ChatMessageCreate only accepts the exact URL
    # /disease/detect returned, which is the image_path it stored, so this is an exact match.
    active_scan = None
    if data.image_url:
        scan_rec = (
            db.query(DiseaseScan)
            .filter(
                DiseaseScan.user_id == user_id,
                DiseaseScan.image_path == data.image_url
            )
            .order_by(DiseaseScan.created_at.desc())
            .first()
        )
        if scan_rec:
            active_scan = {
                "crop": scan_rec.crop_detected,
                "disease": scan_rec.disease_detected,
                "confidence": scan_rec.confidence,
                "is_healthy": scan_rec.is_healthy,
                "treatment": scan_rec.treatment_recommended,
                "pesticide": scan_rec.pesticide_recommended,
                "dosage": scan_rec.dosage,
                "image_url": scan_rec.image_path,
            }

    db.add(ChatMessage(
        session_id=session_id,
        role="user",
        content=data.content,
        message_type=data.message_type,
        image_url=data.image_url,
    ))
    # Title the session from its first message only
    if not recent_messages:
        session.title = data.content[:60] + ("..." if len(data.content) > 60 else "")
    db.commit()  # ends the transaction: the connection goes back to the pool

    # ─── 2. Orchestrator: runs with no database connection checked out ───
    orchestration = orchestrator.process_query(
        user_text=data.content,
        user_farm=active_farm,
        conversation_history=conversation_history,
        active_scan=active_scan,
        farm_location=farm_location,
        language=language,
    )

    # ─── 3. Store the reply: a second, short transaction ───
    # The user may have deleted the session while the orchestrator ran; SQLite does not enforce
    # foreign keys here, so check explicitly instead of storing an orphan reply.
    still_exists = db.query(ChatSession.id).filter(
        ChatSession.id == session_id, ChatSession.user_id == user_id
    ).first()
    if still_exists is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This chat was deleted before the answer was ready.",
        )
    ai_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=orchestration["response_text"],
        message_type="text",
        intent_detected=orchestration["intent_label"],
        models_used=orchestration["models_used"],
        confidence=orchestration["confidence"],
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    resp = ChatMessageResponse.model_validate(ai_msg)
    resp.thought_process = orchestration.get("thought_process")
    resp.suggested_actions = orchestration.get("suggested_actions")
    resp.latency_ms = orchestration.get("latency_ms")
    return resp


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a chat session and all its messages."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    db.delete(session)
    db.commit()
    return MessageResponse(message="Session deleted successfully")

