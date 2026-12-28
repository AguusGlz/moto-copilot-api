# 0003. Orquestación de agentes con código propio

Estado: aceptada. Fecha: 27/12/2026.

## Contexto

El chat va a tener tres agentes: Comparador, Asesor y Taller. Un router decide una sola vez cuál responde, con dos agentes como máximo por pregunta. El proyecto también busca mostrar que se entiende cómo funciona un sistema de agentes.

## Decisión

Escribir el ciclo de los agentes con código propio sobre la API de Claude.

## Alternativas

- **LangGraph.** Trae resueltos el flujo, el estado y los reintentos, pero suma otra capa para aprender y depurar.
- **Managed Agents.** Anthropic opera el ciclo y el entorno, pero está en beta y ata más al proveedor.

## Consecuencias

- Control total del flujo, que además es fácil de explicar.
- Hay que escribir y probar el ciclo, los límites y los reintentos.
- Claude queda detrás de una interfaz, así que los tests no llaman al modelo real.
- Convendría pasar a LangGraph si aparecen flujos largos con pausas y aprobaciones.
