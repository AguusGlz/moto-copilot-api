# Moto Copilot: API

Backend de Moto Copilot, un chat especializado en motos que ayuda a elegir cuál comprar y a mantenerla.

El proyecto también es una muestra de AI Engineering: RAG, agentes, tools, MCP, fallback de modelos y evaluaciones con números.

![Prototipo del chat: rivales de la Himalayan 450, con gráficos y fuentes](docs/design/prototipo/img/chat.png)

*Captura del prototipo. Los valores técnicos son de ejemplo.*

## Estado

En diseño. Este repo tiene la documentación; el código empieza en el próximo PR.

La primera entrega es un chat que funciona de punta a punta, con historial, respuesta progresiva y rechazo de temas ajenos. Después se suman los agentes, el router y el RAG.

## Documentación

| Documento | Qué contiene |
|---|---|
| [Visión](docs/design/01-vision.md) | Casos de uso, alcance y metas |
| [Arquitectura](docs/design/02-arquitectura.md) | Agentes, router, registry y RAG |
| [Backend](docs/design/03-backend.md) | Dominios, datos, endpoints y errores |
| [Frontend](docs/design/04-frontend.md) | Organización, pantallas y prototipo |
| [Tecnologías](docs/design/05-tecnologias.md) | Qué se eligió y por qué |
| [Testing y evaluaciones](docs/design/06-testing.md) | Cómo se mide que funciona |
| [Acceso y límites](docs/design/07-acceso.md) | Login, permisos y límites de uso |
| [Seguridad y precisión](docs/design/08-seguridad.md) | Guardrails, ataques y control de datos |
| [Deploy](docs/design/09-deploy.md) | Dónde y cómo se publica |
| [Entregas](docs/design/10-entregas.md) | Los PR, en orden |

Las decisiones importantes están en [docs/adr](docs/adr/) y el plan de la primera entrega, en [docs/plans](docs/plans/2026-12-24-entrega-1-chat.md).

## Repos

- `moto-copilot-api`: este repo, con el backend y el diseño.
- [`moto-copilot-web`](https://github.com/AguusGlz/moto-copilot-web): el front.

## Sobre los datos

Algunas motos y sus manuales son **ficticios**, creados para probar la búsqueda sin publicar material con copyright. Siempre se identifican como tales, y sus datos nunca se atribuyen a una moto real.
