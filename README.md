# React + TypeScript + Vite :))))

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend enabling type-aware lint rules by installing `oxlint-tsgolint` and editing `.oxlintrc.json`:

```json
{
  "$schema": "./node_modules/oxlint/configuration_schema.json",
  "plugins": ["react", "typescript", "oxc"],
  "options": {
    "typeAware": true
  },
  "rules": {
    "react/rules-of-hooks": "error",
    "react/only-export-components": ["warn", { "allowConstantExport": true }]
  }
}
```

See the [Oxlint rules documentation](https://oxc.rs/docs/guide/usage/linter/rules) for the full list of rules and categories.

## Taller 7 - LAB 13 & LAB 14: Azure AI Language + FastAPI Integrado

### Arquitectura Implementada (ai_service/)
- azure_client.py (LAB 13): Conexión con Azure Cognitive Services (TextAnalyticsClient) para análisis de sentimientos (show_opinion_mining=True, language="es"), extracción de aspectos, frases clave y detección de idioma, con respaldo local automático.
- lambda_function.py (LAB 13): Handler para integración serverless en AWS Lambda + API Gateway.
- test_azure.py (LAB 13): Pruebas automatizadas en consola.
- main.py + index.html (LAB 14): API unificada en FastAPI con modelos Pydantic, interfaz web interactiva y endpoints HTTP (/health, /ai/analyze-feedback, /ai/recommend, /ai/generate-description).

### Ejecución Local
- cd ai_service
- python test_azure.py
- python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
