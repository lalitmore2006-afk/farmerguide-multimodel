"""
AgriMind AI — Disease Detection API Router
Provides image-based plant disease diagnosis, history logging, and farmer feedback endpoints.
"""

import asyncio
import logging
import re
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import UPLOAD_DIR, MAX_UPLOAD_SIZE_MB, ALLOWED_IMAGE_EXTENSIONS
from app.database import get_db
from app.models import User, DiseaseScan, Farm
from app.utils.auth import get_current_user
from app.utils.rate_limit import disease_limiter, enforce
from app.ml.disease_detection import detector, DISEASE_CLASSES
from app.ml.disease_detection.model import InvalidImageError

logger = logging.getLogger(__name__)

# One ViT forward pass already uses every CPU core (torch intra-op threads), so concurrent
# passes only add memory and contention. Requests queue here without holding a worker thread.
_INFERENCE_SLOTS = asyncio.Semaphore(1)

router = APIRouter(prefix="/disease", tags=["Disease Detection (CNN)"])


@router.post("/detect")
async def detect_disease(
    file: UploadFile = File(...),
    farm_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Diagnose plant disease from an uploaded leaf photo using the deep learning CNN model.
    Logs scan result to database and evaluates confidence for expert review threshold.
    """
    enforce(disease_limiter, current_user.id, "Too many scans in a short time. Please wait a minute and try again.")

    # The farm, if given, must belong to the caller.
    if farm_id is not None and not db.query(Farm.id).filter(
        Farm.id == farm_id, Farm.owner_id == current_user.id
    ).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found")

    # 1. Validate file extension
    file_ext = Path(file.filename or "").suffix.lower()
    if file_ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{file_ext}'. Allowed formats: {', '.join(ALLOWED_IMAGE_EXTENSIONS)}"
        )

    # 2. Read file contents & validate size
    image_bytes = await file.read()
    if len(image_bytes) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image size exceeds the {MAX_UPLOAD_SIZE_MB}MB limit."
        )

    # 3. Run inference first, in the threadpool: it is CPU/GPU-bound and would otherwise block
    #    the event loop for every other request. An unreadable image is saved nowhere.
    try:
        async with _INFERENCE_SLOTS:
            prediction = await run_in_threadpool(detector.predict, image_bytes)
    except InvalidImageError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The file could not be read as an image. Please upload a JPG or PNG photo of the leaf.",
        ) from e
    except Exception as e:
        logger.exception("Disease inference failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Disease detection failed. Please try again.",
        ) from e

    # 4. Save the uploaded image under a server-generated name
    file_id = str(uuid.uuid4())
    save_filename = f"{file_id}{file_ext}"
    save_path = UPLOAD_DIR / save_filename
    await run_in_threadpool(save_path.write_bytes, image_bytes)

    # 5. Log scan in DiseaseScan database table
    scan_record = DiseaseScan(
        id=file_id,
        user_id=current_user.id,
        farm_id=farm_id,
        image_path=f"/uploads/{save_filename}",
        crop_detected=prediction["crop"],
        disease_detected=prediction["disease"],
        confidence=prediction["confidence"],
        is_healthy=prediction["is_healthy"],
        treatment_recommended=prediction["treatment"],
        pesticide_recommended=prediction["pesticide"],
        dosage=prediction["dosage"],
        created_at=datetime.now(timezone.utc)
    )
    db.add(scan_record)
    db.commit()
    db.refresh(scan_record)

    # 6. Return response with complete agronomic treatment metadata
    return {
        "scan_id": scan_record.id,
        "image_url": f"/uploads/{save_filename}",
        **prediction
    }


@router.get("/history")
def get_scan_history(
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve history of previous disease scans for the authenticated user."""
    scans = (
        db.query(DiseaseScan)
        .filter(DiseaseScan.user_id == current_user.id)
        .order_by(DiseaseScan.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": s.id,
            "image_url": s.image_path,
            "crop": s.crop_detected,
            "disease": s.disease_detected,
            "confidence": s.confidence,
            "confidence_percentage": f"{round((s.confidence or 0) * 100, 1)}%",
            "is_healthy": s.is_healthy,
            "treatment": s.treatment_recommended,
            "pesticide": s.pesticide_recommended,
            "dosage": s.dosage,
            "feedback_helpful": s.feedback_helpful,
            "created_at": s.created_at
        }
        for s in scans
    ]


@router.post("/{scan_id}/feedback")
def submit_feedback(
    scan_id: str,
    helpful: bool = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit farmer feedback on diagnostic accuracy (used for continuous model retraining)."""
    scan = (
        db.query(DiseaseScan)
        .filter(DiseaseScan.id == scan_id, DiseaseScan.user_id == current_user.id)
        .first()
    )
    if not scan:
        raise HTTPException(status_code=404, detail="Scan record not found.")

    scan.feedback_helpful = helpful
    db.commit()
    return {"message": "Feedback recorded successfully. Thank you for helping improve model accuracy!", "success": True}


# Server-generated upload names only: <uuid4><allowed extension>. Anything else (paths, "..") is a 404.
_UPLOAD_NAME = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}("
    + "|".join(re.escape(ext) for ext in ALLOWED_IMAGE_EXTENSIONS) + r")$"
)


@router.get("/images/{filename}")
def get_scan_image(
    filename: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return a scan image to the user who uploaded it. Images are not public static files."""
    not_found = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found")
    if not _UPLOAD_NAME.fullmatch(filename):
        raise not_found
    owned = db.query(DiseaseScan.id).filter(
        DiseaseScan.image_path == f"/uploads/{filename}",
        DiseaseScan.user_id == current_user.id,
    ).first()
    path = UPLOAD_DIR / filename
    if not owned or not path.is_file():
        raise not_found
    return FileResponse(path, headers={"Cache-Control": "private, max-age=3600"})


@router.get("/classes", dependencies=[Depends(get_current_user)])
def list_supported_diseases():
    """List all 38 plant disease classes supported by the CNN model."""
    summary = {}
    for c in DISEASE_CLASSES:
        crop, disease = c.split("___")
        crop_name = crop.replace("_", " ")
        if crop_name not in summary:
            summary[crop_name] = []
        summary[crop_name].append(disease.replace("_", " "))
    return {
        "total_classes": len(DISEASE_CLASSES),
        "total_crops": len(summary),
        "crops": summary
    }
