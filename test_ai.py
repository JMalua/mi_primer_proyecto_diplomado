import asyncio
import json
from ai_service.openai_client import (
    recommend_space,
    generate_space_description,
    analyze_booking_pattern
)

async def main():
    preferences = {
        "need": "Sala de reuniones",
        "hours": 3,
        "budget": 150000,
        "people": 5,
        "notes": "Buena conexión a internet y ambiente tranquilo"
    }

    spaces = [
        {
            "id": "ESP001",
            "name": "Sala Ejecutiva",
            "capacity": 6,
            "price_per_hour": 40000,
            "wifi": True
        },
        {
            "id": "ESP002",
            "name": "Oficina Privada",
            "capacity": 2,
            "price_per_hour": 25000,
            "wifi": True
        },
        {
            "id": "ESP003",
            "name": "Sala de Conferencias",
            "capacity": 10,
            "price_per_hour": 60000,
            "wifi": True
        }
    ]

    print("--- 1. PROBANDO RECOMENDACIÓN DE ESPACIO ---")
    recommendation = await recommend_space(preferences, spaces)
    print(json.dumps(recommendation, indent=2, ensure_ascii=False))

    print("\n--- 2. PROBANDO GENERACIÓN DE DESCRIPCIÓN ---")
    description = await generate_space_description(spaces[0])
    print(description)

    print("\n--- 3. PROBANDO ANÁLISIS DE RESERVAS ---")
    usage = [
        {"space_id": "ESP001", "date": "2026-11-10", "hour": 8, "bookings": 5},
        {"space_id": "ESP001", "date": "2026-11-10", "hour": 10, "bookings": 12},
        {"space_id": "ESP002", "date": "2026-11-10", "hour": 14, "bookings": 2}
    ]
    analysis = await analyze_booking_pattern(usage)
    print(json.dumps(analysis, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(main())
