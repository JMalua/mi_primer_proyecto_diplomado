import json
from azure_client import (
    analyze_sentiment,
    extract_key_phrases,
    detect_language
)

def lambda_handler(event, context):
    try:
        body = event.get("body", {})
        if isinstance(body, str):
            body = json.loads(body)

        feedback = body.get("feedback", "")
        if not feedback.strip():
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "El comentario es obligatorio"})
            }

        sentiment = analyze_sentiment(feedback)
        phrases = extract_key_phrases(feedback)
        language = detect_language(feedback)

        response = {
            "sentiment": sentiment,
            "key_phrases": phrases,
            "language": language
        }

        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(response, ensure_ascii=False)
        }
    except ValueError as error:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": str(error)})
        }
    except Exception as error:
        print(f"Error en AI Service: {error}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "No fue posible analizar el comentario"})
        }
