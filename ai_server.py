from typing import List, Dict
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from ai_service.openai_client import (
    recommend_space,
    generate_space_description,
    analyze_booking_pattern
)

app = FastAPI(title="Coworking AI Assistant - LAB 12")

BOOKINGS_DB = [
    {
        "id": 1,
        "space_id": "ESP001",
        "space_name": "Sala Ejecutiva",
        "client": "Equipo Desarrollo",
        "date": "2026-11-21",
        "start_hour": 9,
        "duration": 2,
        "total_price": 80000
    },
    {
        "id": 2,
        "space_id": "ESP003",
        "space_name": "Sala de Conferencias",
        "client": "Reunión Directiva",
        "date": "2026-11-21",
        "start_hour": 14,
        "duration": 3,
        "total_price": 180000
    },
    {
        "id": 3,
        "space_id": "ESP002",
        "space_name": "Oficina Privada",
        "client": "Carlos Méndez",
        "date": "2026-11-22",
        "start_hour": 10,
        "duration": 2,
        "total_price": 50000
    }
]

SPACE_PRICES = {
    "ESP001": ("Sala Ejecutiva", 40000),
    "ESP002": ("Oficina Privada", 25000),
    "ESP003": ("Sala de Conferencias", 60000)
}

class RecommendRequest(BaseModel):
    mode: str = "demo"
    preferences: Dict
    spaces: List[Dict]

class DescriptionRequest(BaseModel):
    mode: str = "demo"
    space: Dict

class AnalyzeRequest(BaseModel):
    mode: str = "demo"
    usage_data: List[Dict]

class BookingCreate(BaseModel):
    space_id: str
    client: str
    date: str
    start_hour: int
    duration: int

@app.get("/")
def serve_ui():
    return FileResponse("ai_service/index.html")

@app.post("/api/ai/recommend")
async def api_recommend(req: RecommendRequest):
    return await recommend_space(req.preferences, req.spaces)

@app.post("/api/ai/description")
async def api_description(req: DescriptionRequest):
    desc = await generate_space_description(req.space)
    return {"description": desc}

@app.post("/api/ai/analyze")
async def api_analyze(req: AnalyzeRequest):
    return await analyze_booking_pattern(req.usage_data)

@app.get("/api/calendar/bookings")
def get_bookings(date: str = None):
    if date:
        return [b for b in BOOKINGS_DB if b["date"] == date]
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
