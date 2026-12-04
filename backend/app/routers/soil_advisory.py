from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict
from app.ml.soil_advisory.database import SOIL_BENCHMARKS, CROP_RDF, FERTILIZERS
from app.ml.soil_advisory.engine import evaluate_soil_health, calculate_fertilizer_advisory
from app.utils.auth import get_current_user

# Every endpoint requires a signed-in user.
router = APIRouter(prefix="/soil", tags=["Soil & Fertilizer Advisory"], dependencies=[Depends(get_current_user)])


class SoilAdvisoryRequest(BaseModel):
    crop_name: str = Field(..., description="Target crop (e.g., wheat, rice, cotton, maize, sugarcane, soybean)")
    farm_area_acres: float = Field(..., gt=0, description="Farm area in acres")
    nitrogen: float = Field(..., ge=0, le=1200, description="Available Nitrogen (N) in kg/ha")
    phosphorus: float = Field(..., ge=0, le=200, description="Available Phosphorus (P) in kg/ha")
    potassium: float = Field(..., ge=0, le=1000, description="Available Potassium (K) in kg/ha")
    ph: float = Field(..., ge=3.0, le=12.0, description="Soil pH value (3.0 to 12.0)")
    organic_carbon: float = Field(..., ge=0.0, le=10.0, description="Soil Organic Carbon percentage (%)")
    electrical_conductivity: float = Field(0.5, ge=0.0, le=20.0, description="Electrical Conductivity (EC) in dS/m")
    micronutrients: Optional[Dict[str, float]] = Field(None, description="Optional micronutrient values in ppm (zinc, iron, copper, manganese, boron, sulphur)")


@router.post("/advisory")
async def generate_soil_advisory(req: SoilAdvisoryRequest):
    """
    Evaluates soil health against ICAR Soil Health Card standards and computes
    precision commercial fertilizer bag counts, split application schedule,
    bio-fertilizer recommendations, and soil amendment requirements.
    """
    crop_key = req.crop_name.lower().strip()
    if crop_key not in CROP_RDF:
        available = list(CROP_RDF.keys())
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported crop '{req.crop_name}'. Available crops: {', '.join(available)}"
        )

    soil_eval = evaluate_soil_health(
        n_kg_ha=req.nitrogen,
        p_kg_ha=req.phosphorus,
        k_kg_ha=req.potassium,
        ph=req.ph,
        oc_pct=req.organic_carbon,
        ec_ds_m=req.electrical_conductivity,
        micronutrients=req.micronutrients
    )

    fert_advisory = calculate_fertilizer_advisory(
        crop_key=crop_key,
        farm_area_acres=req.farm_area_acres,
        soil_evaluation=soil_eval
    )

    return {
        "success": True,
        "soil_health": soil_eval,
        "fertilizer_advisory": fert_advisory
    }


@router.get("/benchmarks")
async def get_benchmarks():
    """Returns ICAR standardized soil nutrient threshold classifications."""
    return {
        "success": True,
        "benchmarks": SOIL_BENCHMARKS
    }


@router.get("/crops")
async def get_supported_crops():
    """Returns all crops supported by the precision fertilizer advisory engine."""
    crops = [
        {
            "id": k,
            "crop_name": v["crop_name"],
            "category": v["category"],
            "standard_rdf": v["standard_rdf"],
            "fym_tonnes_per_acre": v["fym_tonnes_per_acre"]
        }
        for k, v in CROP_RDF.items()
    ]
    return {
        "success": True,
        "total": len(crops),
        "crops": crops
    }


@router.get("/fertilizers")
async def get_fertilizers():
    """Returns commercial fertilizer specifications, grades, and prices."""
    return {
        "success": True,
        "fertilizers": FERTILIZERS
    }
