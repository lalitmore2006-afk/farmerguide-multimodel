from app.routers.auth import router as auth_router
from app.routers.farm import router as farm_router
from app.routers.chat import router as chat_router
from app.routers.disease import router as disease_router
from app.routers.crop import router as crop_router
from app.routers.treatment import router as treatment_router
from app.routers.growth_guide import router as growth_guide_router
from app.routers.soil_advisory import router as soil_advisory_router
from app.routers.weather import router as weather_router
from app.routers.market import router as market_router
from app.routers.i18n import router as i18n_router

__all__ = [
    "auth_router",
    "farm_router",
    "chat_router",
    "disease_router",
    "crop_router",
    "treatment_router",
    "growth_guide_router",
    "soil_advisory_router",
    "weather_router",
    "market_router",
    "i18n_router",
]
