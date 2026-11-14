import os
import httpx
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from database import engine, Base, get_db
from models import OrderModel
from auth import (
    UserModel, Token, UserCreate, UserResponse,
    get_password_hash, verify_password, create_access_token,
    get_current_user, require_role
)
from middleware import (
    rate_limit_middleware, rate_limiter,
    call_catalog_with_breaker, catalog_circuit,
    retry_with_backoff
)

# Crear tablas si no existen
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Orders Service con JWT, RBAC & Resiliencia")

# Registrar middleware de Rate Limiting global
app.middleware("http")(rate_limit_middleware)

ANALYTICS_SERVICE_URL = os.getenv("ANALYTICS_SERVICE_URL", "http://analytics-service:8003")
CATALOG_SERVICE_URL = os.getenv("CATALOG_SERVICE_URL", "http://catalog-service:8001")

# Modelos Pydantic para Orders
class OrderCreate(BaseModel):
    space_id: int
    total_price: float

class OrderResponse(BaseModel):
    id: int
    user_email: str
    space_id: int
    total_price: float
    status: str

    class Config:
        from_attributes = True

# --- RUTAS DE AUTENTICACIÓN (LAB 10) ---

@app.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(UserModel).filter(UserModel.email == user_in.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="El correo ya se encuentra registrado.")
    
    hashed_pwd = get_password_hash(user_in.password)
    db_user = UserModel(
        email=user_in.email,
        full_name=user_in.full_name,
        role=user_in.role or "user",
        hashed_password=hashed_pwd
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(UserModel).filter(UserModel.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    return {"access_token": access_token, "token_type": "bearer"}

# --- RUTA PROTEGIDA CON RETRY WITH BACKOFF ---

@app.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: OrderCreate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_order = OrderModel(
        user_email=current_user.email,
        space_id=order_data.space_id,
        total_price=order_data.total_price,
        status="confirmed"
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)

    event_payload = {
        "event_type": "order_created",
        "space_id": db_order.space_id,
        "user_email": db_order.user_email,
        "metadata": {
            "order_id": db_order.id,
            "total_price": db_order.total_price,
            "status": db_order.status
        }
    }

    async def send_analytics_event():
        async with httpx.AsyncClient(timeout=3.0) as client:
            res = await client.post(f"{ANALYTICS_SERVICE_URL}/events", json=event_payload)
            res.raise_for_status()
            return res

    try:
        await retry_with_backoff(send_analytics_event, max_retries=3, base_delay=1.0)
    except Exception as e:
        print(f"Alerta tras reintentos: No se pudo emitir el evento a Analytics: {e}")

    return db_order

# --- RUTA PROTEGIDA CON CIRCUIT BREAKER (LAB 11) ---

@app.get("/catalog/spaces")
async def get_catalog_spaces():
    return await call_catalog_with_breaker(f"{CATALOG_SERVICE_URL}/spaces")

@app.get("/resilience/status")
def resilience_status():
    return {
        "circuit_breaker": {
            "state": catalog_circuit.state,
            "failure_count": catalog_circuit.failure_count,
            "failure_threshold": catalog_circuit.failure_threshold,
            "recovery_timeout": catalog_circuit.recovery_timeout
        },
        "rate_limiter": {
            "max_requests": rate_limiter.max_requests,
            "window_seconds": rate_limiter.window_seconds,
            "tracked_ips": len(rate_limiter.requests)
        }
    }

# --- RUTA PROTEGIDA POR ROL RBAC ---

@app.get("/admin/dashboard")
def admin_dashboard(current_user: UserModel = Depends(require_role("admin"))):
    return {
        "mensaje": "Acceso autorizado al panel de administración",
        "admin_email": current_user.email,
        "role": current_user.role
    }

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "orders-service"}
