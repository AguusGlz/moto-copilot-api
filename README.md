# Moto Copilot: API

Backend de Moto Copilot, un chat especializado en motos que ayuda a elegir cuál comprar y a mantenerla.

El proyecto también es una muestra de AI Engineering: RAG, agentes, tools, MCP, fallback de modelos y evaluaciones con números.

![Pantalla de inicio de Moto Copilot, con preguntas para comparar, elegir y mantener una moto](docs/img/inicio.png)

*Así se ve hoy, con el front de [`moto-copilot-web`](https://github.com/AguusGlz/moto-copilot-web). Los gráficos y las fuentes todavía están en el [prototipo](docs/design/prototype/img/chat.png).*

## Estado

En desarrollo. La API guarda conversaciones, responde de forma progresiva y rechaza los temas que no son de motos. Por defecto usa respuestas simuladas, y en ese modo el control de tema es solo una demostración: rechaza recetas.

La primera entrega es un chat que funciona de punta a punta, con historial, respuesta progresiva y rechazo de temas ajenos. Después se suman los agentes, el router y el RAG.

## Cómo levantarlo

Hace falta [Docker](https://docs.docker.com/get-started/get-docker/). No se necesita una clave de Claude: por defecto, la API no llama al modelo.

```bash
docker compose up --build
```

Para usarla desde el chat, hay que levantar también el [front](https://github.com/AguusGlz/moto-copilot-web#cómo-levantarlo).

La API queda en <http://localhost:8000>. En [/health](http://localhost:8000/health) se ve si responde junto con la base, y en [/docs](http://localhost:8000/docs), sus endpoints.

Para ver una respuesta llegar de a poco:

```bash
id=$(curl -s -X POST localhost:8000/v1/conversations | grep -oE '[0-9a-f-]{36}' | head -1)
curl -N localhost:8000/v1/conversations/$id/messages -H 'Content-Type: application/json' \
  -d '{"client_message_id": "11111111-1111-4111-8111-111111111111", "agent": "auto", "content": "Hola"}'
```

## Desarrollo

Hace falta [uv](https://docs.astral.sh/uv/), que también instala Python 3.13.

```bash
docker compose up -d --wait db   # PostgreSQL, con una base aparte para los tests
uv sync
uv run pytest
```

Los controles que corren en cada PR:

```bash
uv run ruff check
uv run ruff format --check
uv run mypy src
uv run python scripts/export_openapi.py --check   # sin --check, lo actualiza
bash scripts/check_public.sh     # sin claves, emails reales ni registros internos
```

El control de tema se mide aparte, con el modelo real. Son 75 consultas y tienen costo:

```bash
LLM_PROVIDER=claude ANTHROPIC_API_KEY=... uv run python -m evals.run_scope
```

## Documentación

| Documento | Qué contiene |
|---|---|
| [Visión](docs/design/01-vision.md) | Casos de uso, alcance y metas |
| [Arquitectura](docs/design/02-architecture.md) | Agentes, router, registry y RAG |
| [Backend](docs/design/03-backend.md) | Dominios, datos, endpoints y errores |
| [Frontend](docs/design/04-frontend.md) | Organización, pantallas y prototipo |
| [Tecnologías](docs/design/05-technology.md) | Qué se eligió y por qué |
| [Testing y evaluaciones](docs/design/06-testing.md) | Cómo se mide que funciona |
| [Acceso y límites](docs/design/07-access.md) | Login, permisos y límites de uso |
| [Seguridad y precisión](docs/design/08-security.md) | Guardrails, ataques y control de datos |
| [Deploy](docs/design/09-deploy.md) | Dónde y cómo se publica |
| [Entregas](docs/design/10-deliveries.md) | Los PR, en orden |

Las decisiones importantes están en [docs/adr](docs/adr/) y el plan de la primera entrega, en [docs/plans](docs/plans/2026-12-24-delivery-1-chat.md).

## Repos

- `moto-copilot-api`: este repo, con el backend y el diseño.
- [`moto-copilot-web`](https://github.com/AguusGlz/moto-copilot-web): el front.

## Sobre los datos

Algunas motos y sus manuales son **ficticios**, creados para probar la búsqueda sin publicar material con copyright. Siempre se identifican como tales, y sus datos nunca se atribuyen a una moto real.
