"""
AgriMind AI — Farm Management Router
CRUD operations for farms and farm crops.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Farm, FarmCrop
from app.schemas import (
    FarmCreate, FarmUpdate, FarmResponse,
    FarmCropCreate, FarmCropResponse,
    MessageResponse
)
from app.utils.auth import get_current_user

router = APIRouter(prefix="/farms", tags=["Farm Management"])


# ─── Farm CRUD ────────────────────────────────────────────────────────────────

@router.post("/", response_model=FarmResponse, status_code=status.HTTP_201_CREATED)
def create_farm(
    data: FarmCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new farm for the current user."""
    farm = Farm(owner_id=current_user.id, **data.model_dump())
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return FarmResponse.model_validate(farm)


@router.get("/", response_model=list[FarmResponse])
def list_farms(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all farms belonging to the current user."""
    farms = db.query(Farm).filter(Farm.owner_id == current_user.id).all()
    return [FarmResponse.model_validate(f) for f in farms]


@router.get("/{farm_id}", response_model=FarmResponse)
def get_farm(
    farm_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific farm by ID."""
    farm = db.query(Farm).filter(
        Farm.id == farm_id, Farm.owner_id == current_user.id
    ).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return FarmResponse.model_validate(farm)


@router.patch("/{farm_id}", response_model=FarmResponse)
def update_farm(
    farm_id: str,
    data: FarmUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a farm's details."""
    farm = db.query(Farm).filter(
        Farm.id == farm_id, Farm.owner_id == current_user.id
    ).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(farm, key, value)
    
    db.commit()
    db.refresh(farm)
    return FarmResponse.model_validate(farm)


@router.delete("/{farm_id}", response_model=MessageResponse)
def delete_farm(
    farm_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a farm."""
    farm = db.query(Farm).filter(
        Farm.id == farm_id, Farm.owner_id == current_user.id
    ).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    
    db.delete(farm)
    db.commit()
    return MessageResponse(message="Farm deleted successfully")


# ─── Farm Crop CRUD ──────────────────────────────────────────────────────────

@router.post("/{farm_id}/crops", response_model=FarmCropResponse, status_code=status.HTTP_201_CREATED)
def add_crop_to_farm(
    farm_id: str,
    data: FarmCropCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a crop to a farm."""
    farm = db.query(Farm).filter(
        Farm.id == farm_id, Farm.owner_id == current_user.id
    ).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    
    crop = FarmCrop(farm_id=farm_id, **data.model_dump())
    db.add(crop)
    db.commit()
    db.refresh(crop)
    return FarmCropResponse.model_validate(crop)


@router.get("/{farm_id}/crops", response_model=list[FarmCropResponse])
def list_farm_crops(
    farm_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all crops on a farm."""
    farm = db.query(Farm).filter(
        Farm.id == farm_id, Farm.owner_id == current_user.id
    ).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    
    crops = db.query(FarmCrop).filter(FarmCrop.farm_id == farm_id).all()
    return [FarmCropResponse.model_validate(c) for c in crops]
