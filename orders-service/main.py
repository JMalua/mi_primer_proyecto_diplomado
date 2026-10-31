from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
import os
from dotenv import load_dotenv
import httpx

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:CoworkingPass2026!@coworking-orders-db.ct2ig8a2g3m9.us-east-2.rds.amazonaws.com:5432/orders_db"
)
ANALYTICS_SERVICE_URL = os.getenv("ANALYTICS_SERVICE_URL", "http://127.0.0.1:8003")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String, nullable=False)
    space_id = Column(Integer, nullable=False)
    total_price = Column(Float, nullable=False)
    status = Column(String, default="confirmed")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Orders Service")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class OrderCreate(BaseModel):
    user_email: str
    space_id: int
    total_price: float

@app.get("/health")
def health():
    return {"status": "ok", "service": "orders-service", "database": "postgresql_rds"}

@app.post("/orders")
def create_order(order_data: OrderCreate, db: Session = Depends(get_db)):
    # 1. Guardar en PostgreSQL (AWS RDS)
    new_order = Order(
        user_email=order_data.user_email,
        space_id=order_data.space_id,
        total_price=order_data.total_price,
        status="confirmed"
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    # 2. Emitir evento HTTP automático a Analytics (MongoDB Atlas)
    try:
        with httpx.Client(timeout=3.0) as client:
            client.post(
                f"{ANALYTICS_SERVICE_URL}/events",
                json={
                    "event_type": "order_created",
                    "space_id": new_order.space_id,
                    "user_email": new_order.user_email,
                    "metadata": {
                        "order_id": new_order.id,
                        "total_price": float(new_order.total_price),
                        "status": new_order.status
                    }
                }
            )
    except Exception as e:
        print(f"Alerta: No se pudo emitir el evento a Analytics: {e}")

    return new_order

@app.get("/orders")
def get_orders(db: Session = Depends(get_db)):
    return db.query(Order).all()
