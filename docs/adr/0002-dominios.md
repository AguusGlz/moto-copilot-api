# 0002. Backend organizado por dominios

Estado: aceptada. Fecha: 27/12/2026.

## Contexto

El backend va a crecer por temas del producto: chat, agentes, tools, motos, manuales, perfil y acceso. Hay que poder encontrar y cambiar cada tema sin recorrer todo el código.

## Decisión

Agrupar el código por dominio. Cada uno tiene sus rutas, su lógica y su acceso a datos.

- Un dominio usa a otro solo por su `service`, nunca por su `repository`.
- `shared` no importa nada de los dominios.
- Claude, los embeddings y la API de motos se usan detrás de una interfaz.

## Alternativas

- **Hexagonal por capas.** Separa de forma estricta la lógica de la infraestructura, pero un cambio chico obliga a recorrer varias capas. De ahí tomamos la idea de usar interfaces para los servicios externos.

## Consecuencias

- Todo lo de un tema está junto, en archivos chicos.
- La misma estructura se repite en cada dominio.
- Los tests pueden reemplazar los servicios externos y no hacen llamadas reales.
- Se revisa la decisión si la lógica crece tanto que necesita capas estrictas.
