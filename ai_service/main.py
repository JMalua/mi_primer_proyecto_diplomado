import os
import logging
from typing import List, Dict, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from openai_client import (
    recommend_space,
    generate_space_description,
    analyze_booking_pattern
)
from azure_client import (
    analyze_sentiment,
    extract_key_phrases,
    detect_language
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai-service")

app = FastAPI(
    title="AI Service — Coworking AI Assistant",
    description="Servicio integrado de IA con OpenAI (LAB 12) y Azure Cognitive Services (LAB 13/14)",
    version="1.0.0"
)

# --------------------------------------------------
# MODELOS DE DATOS (LAB 14)
# --------------------------------------------------
class RecommendationRequest(BaseModel):
    user_preferences: Dict
    available_spaces: List[Dict] = Field(..., min_length=1)

class FeedbackRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=2000)
    space_id: Optional[str] = None
    user_email: Optional[str] = None

class SpaceDescriptionRequest(BaseModel):
    name: str = Field(..., min_length=2)
    location: Optional[str] = "Mocoa, Putumayo"
    capacity: int = Field(..., gt=0)
    price_per_hour: Optional[float] = 40000
    amenities: Optional[List[str]] = []

class BookingCreate(BaseModel):
    space_id: str
    client: str
    date: str
    start_hour: int
    duration: int

BOOKINGS_DB = [
    {"id": 1, "space_id": "ESP001", "space_name": "Sala Ejecutiva", "client": "Equipo Desarrollo", "date": "2026-11-28", "start_hour": 9, "duration": 2, "total_price": 80000},
    {"id": 2, "space_id": "ESP003", "space_name": "Sala de Conferencias", "client": "Reunión Directiva", "date": "2026-11-28", "start_hour": 14, "duration": 3, "total_price": 180000}
]

SPACE_PRICES = {
    "ESP001": ("Sala Ejecutiva", 40000),
    "ESP002": ("Oficina Privada", 25000),
    "ESP003": ("Sala de Conferencias", 60000)
}

# --------------------------------------------------
# INTERFAZ VISUAL WEB
# --------------------------------------------------
@app.get("/")
def serve_ui():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return FileResponse(os.path.join(base_dir, "index.html"))

# --------------------------------------------------
# ENDPOINTS OFICIALES DEL TALLER 7 (LAB 13 & LAB 14)
# --------------------------------------------------
@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "ai",
        "version": "1.0.0"
    }

@app.post("/ai/recommend")
async def recommend(request: RecommendationRequest):
    try:
        result = await recommend_space(
            request.user_preferences,
            request.available_spaces
        )
        return {
            "success": True,
            "recommendation": result
        }
    except Exception as e:
        logger.error(f"Error en /ai/recommend: {e}")
        raise HTTPException(status_code=500, detail="Error al generar recomendación de espacio")

@app.post("/ai/analyze-feedback")
def analyze_feedback(request: FeedbackRequest):
    try:
        sentiment = analyze_sentiment(request.text)
        key_phrases = extract_key_phrases(request.text)
        language = detect_language(request.text)

        return {
            "success": True,
            "analysis": {
                "sentiment": sentiment,
                "key_phrases": key_phrases,
                "language": language,
                "space_id": request.space_id
            }
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error en /ai/analyze-feedback: {e}")
        raise HTTPException(status_code=500, detail="No fue posible analizar el comentario")

@app.post("/ai/generate-description")
async def generate_description(space: SpaceDescriptionRequest):
    try:
        space_data = space.model_dump() if hasattr(space, "model_dump") else space.dict()
        description = await generate_space_description(space_data)
        return {
            "success": True,
            "description": description
        }
    except Exception as e:
        logger.error(f"Error en /ai/generate-description: {e}")
        raise HTTPException(status_code=500, detail="Error al generar la descripción del espacio")

@app.post("/ai/analyze-bookings")
async def analyze_bookings(payload: Dict):
    return await analyze_booking_pattern(payload.get("usage_data", []))

# --------------------------------------------------
# ENDPOINTS CALENDARIO
# --------------------------------------------------
@app.get("/api/calendar/bookings")
def get_bookings():
    return BOOKINGS_DB

@app.post("/api/calendar/bookings")
def create_booking(booking: BookingCreate):
    if booking.space_id not in SPACE_PRICES:
        raise HTTPException(status_code=400, detail="Espacio no válido")
    new_end = booking.start_hour + booking.duration
    for b in BOOKINGS_DB:
        if b["space_id"] == booking.space_id and b["date"] == booking.date:
            existing_end = b["start_hour"] + b["duration"]
            if not (new_end <= b["start_hour"] or booking.start_hour >= existing_end):
                raise HTTPException(
                    status_code=409,
                    detail=f"Conflicto de horario: {b['space_name']} ya está reservada de {b['start_hour']}:00 a {existing_end}:00"
                )
    space_name, price_hour = SPACE_PRICES[booking.space_id]
    new_id = max([b["id"] for b in BOOKINGS_DB], default=0) + 1
    new_record = {
        "id": new_id,
        "space_id": booking.space_id,
        "space_name": space_name,
        "client": booking.client or "Usuario Coworking",
        "date": booking.date,
        "start_hour": booking.start_hour,
        "duration": booking.duration,
        "total_price": price_hour * booking.duration
    }
    BOOKINGS_DB.append(new_record)
    return new_record

@app.delete("/api/calendar/bookings/{booking_id}")
def delete_booking(booking_id: int):
    global BOOKINGS_DB
    BOOKINGS_DB = [b for b in BOOKINGS_DB if b["id"] != booking_id]
    return {"deleted": booking_id}
