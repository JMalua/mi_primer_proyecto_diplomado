from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "analytics_db")

client = AsyncIOMotorClient(MONGODB_URL)
db = client[DATABASE_NAME]
events_collection = db["events"]

app = FastAPI(title="Analytics Service")

class EventPayload(BaseModel):
    event_type: str
    space_id: int | None = None
    user_email: str | None = None
    metadata: dict | None = None

@app.get("/health")
async def health():
    try:
        await client.admin.command("ping")
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    return {"status": "ok", "service": "analytics-service", "mongodb": db_status}

@app.post("/events")
async def record_event(event: EventPayload):
    data = event.model_dump()
    result = await events_collection.insert_one(data)
    return {"status": "recorded", "event_id": str(result.inserted_id)}

@app.get("/events")
async def list_events():
    events = []
    cursor = events_collection.find({}, {"_id": 0}).limit(50)
    async for doc in cursor:
        events.append(doc)
    return events
