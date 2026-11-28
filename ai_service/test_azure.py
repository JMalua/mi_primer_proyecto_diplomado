from azure_client import (
    analyze_sentiment,
    extract_key_phrases,
    detect_language
)

feedback = """
El espacio de coworking es excelente.
La conexión a internet es muy rápida,
pero las sillas son incómodas y la atención
del personal es demasiado lenta.
"""

sentiment = analyze_sentiment(feedback)
print("\n--- ANÁLISIS DE SENTIMIENTOS ---")
print(sentiment)

phrases = extract_key_phrases(feedback)
print("\n--- FRASES CLAVE ---")
print(phrases)

language = detect_language(feedback)
print("\n--- IDIOMA DETECTADO ---")
print(language)
