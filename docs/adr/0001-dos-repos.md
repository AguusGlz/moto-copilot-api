# 0001. Dos repos: API y web

Estado: aceptada. Fecha: 27/12/2026.

## Contexto

Moto Copilot tiene un backend en Python y un front en TypeScript. Usan herramientas, tests y tiempos de publicación distintos.

## Decisión

Usar dos repos:

- `moto-copilot-api`: backend, MCP Garage, evaluaciones y documentación de diseño.
- `moto-copilot-web`: front y tests de punta a punta.

La API publica su contrato en `openapi.json` y el front genera sus tipos con él.

## Alternativas

- **Un solo repo.** Un cambio que toca las dos partes entra en un único PR, pero mezcla dos ecosistemas y dos publicaciones.

## Consecuencias

- Cada parte se versiona, se prueba y se publica por separado.
- Un cambio que toca los dos lados necesita dos PR: primero la API y después el front.
- La API no puede romper el front que ya está publicado.
- Se revisa la decisión si coordinar los cambios cuesta demasiado.
