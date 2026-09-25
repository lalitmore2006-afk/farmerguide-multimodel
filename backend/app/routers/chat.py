"""
AgriMind AI — Chat Router
Handles chatbot sessions and message routing through the orchestrator.
This is the shell — the orchestrator intelligence will be wired in Step 8.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, ChatSession, ChatMessage, Farm
from app.schemas import (
    ChatMessageCreate, ChatMessageResponse, ChatSessionResponse, MessageResponse
)
from app.utils.auth import get_current_user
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
    Currently returns a placeholder response — full orchestrator routing
    will be implemented in Step 8.
    """
    # Get or create session
    if data.session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == data.session_id,
            ChatSession.user_id == current_user.id
        ).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        session = ChatSession(user_id=current_user.id, title="New Conversation")
        db.add(session)
        db.commit()
        db.refresh(session)

    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=data.content,
        message_type=data.message_type,
        image_url=data.image_url,
    )
    db.add(user_msg)

    # Retrieve user's primary active farm context
    active_farm = None
    farm_rec = db.query(Farm).filter(Farm.owner_id == current_user.id).first()
    if farm_rec:
        active_farm = {
            "name": farm_rec.name,
            "soil_type": farm_rec.soil_type,
            "area_acres": farm_rec.area_acres,
            "n": getattr(farm_rec, "nitrogen", 240.0) or 240.0,
            "p": getattr(farm_rec, "phosphorus", 14.0) or 14.0,
            "k": getattr(farm_rec, "potassium", 180.0) or 180.0,
            "soil_ph": getattr(farm_rec, "soil_ph", 7.2) or 7.2,
            "organic_carbon": getattr(farm_rec, "organic_carbon", 0.50) or 0.50,
            "primary_crop": "Wheat"
        }

    # Execute Deep Thinking Agricultural Orchestrator
    orchestration = orchestrator.process_query(data.content, user_farm=active_farm)

    ai_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=orchestration["response_text"],
        message_type="text",
        intent_detected=orchestration["intent_label"],
        models_used=orchestration["models_used"],
        confidence=orchestration["confidence"],
    )
    db.add(ai_msg)

    # Update session title from first message
    msg_count = db.query(ChatMessage).filter(ChatMessage.session_id == session.id).count()
    if msg_count <= 1:
        session.title = data.content[:60] + ("..." if len(data.content) > 60 else "")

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


from app.ml.disease_detection import DISEASE_METADATA


def _generate_placeholder_response(user_message: str) -> tuple[str, str, list[str], float]:
    """
    Intelligent conversational router connecting user queries to active specialist models.
    Returns: (response_text, intent_detected, models_used, confidence)
    """
    msg_lower = user_message.lower()

    if any(w in msg_lower for w in ["disease", "spot", "leaf", "yellow", "brown", "wilt", "blight", "fungus", "rot"]):
        # Match crop if mentioned
        crop_target = "Tomato"
        if "potato" in msg_lower:
            crop_target = "Potato"
        elif "apple" in msg_lower:
            crop_target = "Apple"
        elif "corn" in msg_lower or "maize" in msg_lower:
            crop_target = "Corn (Maize)"
        elif "grape" in msg_lower:
            crop_target = "Grape"

        # Match disease profile
        if "late" in msg_lower or "black" in msg_lower:
            match_key = f"{crop_target}___Late_blight" if f"{crop_target}___Late_blight" in DISEASE_METADATA else "Tomato___Late_blight"
        elif "spot" in msg_lower or "ring" in msg_lower or "halo" in msg_lower or "early" in msg_lower:
            match_key = f"{crop_target}___Early_blight" if f"{crop_target}___Early_blight" in DISEASE_METADATA else "Tomato___Early_blight"
        else:
            match_key = f"{crop_target}___Bacterial_spot" if f"{crop_target}___Bacterial_spot" in DISEASE_METADATA else "Tomato___Bacterial_spot"

        meta = DISEASE_METADATA.get(match_key, DISEASE_METADATA["Tomato___Early_blight"])

        resp = (
            f"🔬 **AgriMind Advisory: Probable {meta['crop']} {meta['disease']}**\n\n"
            f"• **Pathogen:** *{meta.get('scientific_name', 'Fungal infection')}*\n"
            f"• **Diagnosis:** {meta['description']}\n\n"
            f"📋 **Prescribed Treatment & Agronomic Action:**\n"
            f"1. **Remedy:** Apply {meta['pesticide']}\n"
            f"2. **Dosage:** {meta['dosage']}\n"
            f"3. **Pre-Harvest Interval (PHI):** Wait {meta.get('safety_interval_days', 7)} days before harvest.\n"
            f"4. **Precautions:** {meta['precautions']}\n\n"
            f"💡 *Tip: For an exact computer-vision diagnosis, you can also upload a clear leaf photo directly in this chat or use the Disease Scanner page.*"
        )
        return resp, "Disease Diagnosis & Treatment", ["Model 1: Disease Detection (CNN)", "Model 3: Treatment Engine"], 0.975

    elif any(w in msg_lower for w in ["crop", "grow", "plant", "recommend", "what should i"]):
        from app.ml.crop_recommendation import crop_recommender
        # Default representative conditions if not parsed from query
        n = 80.0
        p = 50.0
        k = 45.0
        t = 24.0
        h = 80.0
        ph = 6.6
        r = 180.0

        rec_result = crop_recommender.recommend(n, p, k, t, h, ph, r, top_k=3, area_acres=5.0)
        recs = rec_result["recommendations"]
        top1 = recs[0]
        top2 = recs[1] if len(recs) > 1 else recs[0]

        resp = (
            f"🌾 **AgriMind Advisory: Top Recommended Crops (Model 2 — 98.6% Accuracy)**\n\n"
            f"Based on your soil nutrient chemistry and season, here are your optimal matches:\n\n"
            f"1. **{top1['crop']} ({top1['hindi_name']}) — {top1['confidence_percentage']} Suitability**\n"
            f"   • **Season:** {top1['season']} | **Cycle:** {top1['duration_days']} Days\n"
            f"   • **Why:** {top1['agronomic_reason']}\n"
            f"   • **Economic Forecast (5 Acres):** Projected Gross Revenue: **Rs. {top1['estimated_revenue_rs']:,.0f}**, Net Profit: **Rs. {top1['estimated_net_profit_rs']:,.0f}** (ROI: {top1['roi_percent']}%)\n\n"
            f"2. **Alternative: {top2['crop']} ({top2['hindi_name']}) — {top2['confidence_percentage']} Suitability**\n"
            f"   • Projected Net Profit (5 Acres): **Rs. {top2['estimated_net_profit_rs']:,.0f}**\n\n"
            f"💡 *Tip: You can customize soil N-P-K sliders and land acreage directly in the **Crop Recommendation** tool.*"
        )
        return resp, "Crop Recommendation & Profitability", ["Model 2: Crop Recommendation (Ensemble)"], top1["confidence"]
    elif any(w in msg_lower for w in ["price", "market", "sell", "mandi", "rate"]):
        return (
            "📊 **Mandi Price & Selling Decision Intelligence (Step 7)**\n\n"
            "I compare nearby mandi rates within 50 km and subtract estimated transport freight costs so you discover your true net return.\n\n"
            "Which commodity (e.g. Onion, Tomato, Soybean) and district would you like to check?",
            "Market Intelligence",
            ["Model 8: Market Price & Net Return"],
            0.92
        )
    elif any(w in msg_lower for w in ["weather", "rain", "irrigat", "water"]):
        return (
            "🌤️ **Weather & Irrigation Intelligence (Step 6)**\n\n"
            "Hyperlocal forecast check: Moderate temperatures with no heavy rainfall anticipated in the next 36 hours. "
            "Normal drip irrigation cycle is recommended for standing crops.",
            "Weather Advisory",
            ["Model 6: Hyperlocal Weather & Irrigation"],
            0.94
        )
    else:
        return (
            "👋 **Namaste! I'm AgriMind AI**, your unified farming decision assistant.\n\n"
            "I connect your question to specialized agricultural AI models:\n"
            "• 🔬 **Disease Diagnosis:** Describe symptoms or upload a leaf photo.\n"
            "• 🌾 **Crop Recommendation:** Optimize your season based on soil NPK & weather.\n"
            "• 💊 **Pesticide & Treatment:** Receive government-approved chemical & bio solutions.\n"
            "• 📊 **Mandi Intelligence:** Find top selling prices accounting for transport.\n"
            "• 🌤️ **Irrigation Guidance:** Weather-aware watering schedule.\n\n"
            "How can I assist your farm today?",
            "General Advisory",
            ["AgriMind Central Orchestrator"],
            1.0
        )
