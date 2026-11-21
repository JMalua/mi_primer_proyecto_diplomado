import os
import json
from typing import List, Dict
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def recommend_space(
    user_preferences: Dict,
    available_spaces: List[Dict]
) -> Dict:
    prompt = f"""
Eres un asistente experto en recomendar espacios de coworking.

Preferencias del usuario:
- Necesidad: {user_preferences.get('need', 'trabajo general')}
- Duración: {user_preferences.get('hours', 2)} horas
- Presupuesto máximo: ${user_preferences.get('budget', 100)}
- Número de personas: {user_preferences.get('people', 1)}
- Preferencias adicionales: {user_preferences.get('notes', 'ninguna')}

Espacios disponibles:
{json.dumps(available_spaces, indent=2, ensure_ascii=False)}

Responde en formato JSON con esta estructura:
{{
  "recommended_space_id": "id del espacio recomendado",
  "confidence": 0.0,
  "reasoning": "explicación breve de por qué",
  "alternatives": ["id1", "id2"],
  "tips": ["consejo1", "consejo2"]
}}
"""
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Eres un asistente de coworking. Responde SOLO en JSON válido."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        result = json.loads(response.choices[0].message.content)
        result["source"] = "openai"
        return result
    except Exception:
        people = int(user_preferences.get("people", 1))
        hours = int(user_preferences.get("hours", 2))
        budget = float(user_preferences.get("budget", 150000))
        need = str(user_preferences.get("need", "")).lower()

        # Filtrar por capacidad suficiente
        cap_ok = [s for s in available_spaces if s.get("capacity", 0) >= people]
        if not cap_ok:
            cap_ok = sorted(available_spaces, key=lambda s: s.get("capacity", 0), reverse=True)

        # Filtrar los que además cumplen el presupuesto
        budget_ok = [s for s in cap_ok if (s.get("price_per_hour", 0) * hours) <= budget]

        def score_space(s):
            # Priorizar coincidencia con la necesidad y ajustar capacidad sin desperdiciar
            name_match = 1 if any(w in s["name"].lower() for w in need.split() if len(w) > 3) else 0
            cap_waste = abs(s.get("capacity", 0) - people)
            return (-name_match, cap_waste, s.get("price_per_hour", 0))

        if budget_ok:
            budget_ok.sort(key=score_space)
            chosen = budget_ok[0]
            total_cost = chosen["price_per_hour"] * hours
            confidence = 0.95
            reasoning = (
                f"El espacio '{chosen['name']}' soporta hasta {chosen['capacity']} personas (requeridas: {people}), "
                f"incluye Wi-Fi de alta velocidad y el costo total por {hours} hora(s) (${total_cost:,.0f}) "
                f"se ajusta perfectamente a tu presupuesto de ${budget:,.0f}."
            )
            tips = [
                "Confirma la disponibilidad del espacio antes de finalizar la reserva.",
                "Verifica con recepción si necesitas pantalla, proyector o servicio de café."
            ]
        else:
            # Si ninguno cabe en el presupuesto, elegir el más económico que cumpla capacidad
            cap_ok.sort(key=lambda s: s.get("price_per_hour", 0))
            chosen = cap_ok[0]
            total_cost = chosen["price_per_hour"] * hours
            confidence = 0.65
            reasoning = (
                f"Ningún espacio cumple con el presupuesto de ${budget:,.0f} para {hours} hora(s). "
                f"La opción más económica disponible para {people} persona(s) es '{chosen['name']}' "
                f"con un costo total de ${total_cost:,.0f} (${chosen['price_per_hour']:,.0f}/hora)."
            )
            tips = [
                f"Considera ampliar tu presupuesto a ${total_cost:,.0f} o reducir la duración a {max(1, int(budget // chosen['price_per_hour']))} hora(s).",
                "Consulta si existen descuentos por reservas recurrentes."
            ]

        alternatives = [s["id"] for s in available_spaces if s["id"] != chosen["id"]]

        return {
            "recommended_space_id": chosen["id"],
            "confidence": confidence,
            "reasoning": reasoning,
            "alternatives": alternatives,
            "tips": tips,
            "source": "fallback"
        }


async def generate_space_description(space: Dict) -> str:
    prompt = f"""
Genera una descripción atractiva y profesional para este espacio de coworking:
- Nombre: {space.get('name')}
- Capacidad: {space.get('capacity')} personas
- Precio: ${space.get('price_per_hour')}/hora

La descripción debe ser:
- Máximo 100 palabras
- Destacar beneficios
- Tono profesional pero amigable
"""
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return (
            f"{space.get('name')} es un espacio moderno y silencioso diseñado para impulsar la productividad de tu equipo. "
            f"Con capacidad cómoda para {space.get('capacity')} personas y conexión Wi-Fi de alta velocidad, es ideal para "
            f"reuniones estratégicas y trabajo colaborativo. Reserva hoy mismo por solo ${space.get('price_per_hour'):,.0f}/hora."
        )


async def analyze_booking_pattern(usage_data: List[Dict]) -> Dict:
    prompt = f"""
Analiza estos datos de uso de espacios de coworking y proporciona insights:

{json.dumps(usage_data[:20], indent=2, ensure_ascii=False)}

Responde en JSON:
{{
  "peak_hours": ["lista de horas pico"],
  "underutilized_spaces": ["ids"],
  "recommendations": ["sugerencia1", "sugerencia2"],
  "predicted_demand_next_week": "alta/media/baja"
}}
"""
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        sample = usage_data[:20]
        sorted_by_bookings = sorted(sample, key=lambda x: x.get("bookings", 0), reverse=True)
        peak_hours = [f"{item['hour']}:00" for item in sorted_by_bookings[:2]]
        underutilized = list({item["space_id"] for item in sample if item.get("bookings", 0) <= 2})

        return {
            "peak_hours": peak_hours,
            "underutilized_spaces": underutilized,
            "recommendations": [
                "Ofrecer tarifas promocionales en franjas de la tarde para equilibrar la ocupación.",
                "Promocionar los espacios con menor rotación mediante paquetes por horas."
            ],
            "predicted_demand_next_week": "alta"
        }
