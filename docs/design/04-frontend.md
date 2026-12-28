# Frontend
## Organización
El código se agrupa por funcionalidad, no por tipo de archivo. Todo lo del chat vive junto, y lo que usan varias funcionalidades va en shared.
```
moto-copilot-web/
├── src/
│   ├── app/                 rutas, providers, layout
│   ├── features/
│   │   ├── chat/
│   │   │   ├── components/  mensajes, entrada, actividad
│   │   │   │   ├── Composer.tsx
│   │   │   │   └── Composer.spec.tsx   su test, al lado
│   │   │   ├── hooks/       useChatStream
│   │   │   ├── model/       reducer y tipos
│   │   │   └── api/
│   │   ├── compare/         radar, barras y tabla
│   │   ├── profile/         perfil y garage
│   │   ├── sources/         panel de fuentes
│   │   ├── auth/            login y sesión
│   │   └── admin/           usuarios y aprobaciones
│   ├── shared/
│   │   ├── api/             cliente y tipos generados
│   │   ├── ui/              botones, paneles, avisos
│   │   └── lib/
│   └── test/                utilidades y mocks
└── e2e/                     Playwright
```
Cada funcionalidad es un módulo: no importa archivos internos de otra, usa solo lo que esa carpeta exporta. Cada test va al lado de su archivo; solo los de punta a punta van aparte, en e2e.
El front habla directo con FastAPI, sin un servidor intermedio.
## Patrones
| Necesidad | Decisión |
|---|---|
| Datos del servidor | TanStack Query: caché, carga y reintentos |
| Respuesta en curso | Un reducer que procesa los eventos en orden |
| Lógica y presentación | Hooks con la lógica; componentes que solo muestran |
| Contrato con el backend | Tipos generados desde OpenAPI |
| Estado compartible | En la URL, por ejemplo las motos comparadas |
| Estado global | No se agrega una librería hasta que haga falta |
Los eventos se leen con fetch, porque EventSource no permite enviar un POST. Los tipos de cada evento se definen aparte, ya que OpenAPI no los describe bien.
## Prototipos
Se pueden recorrer en prototipo/index.html. Los valores técnicos son de ejemplo.
Inicio, con el selector de agente abierto.
![Inicio y selector de agente](prototipo/img/agentes.png)
Respuesta del Comparador, con gráficos y fuentes.
![Respuesta con tabla y fuentes](prototipo/img/chat.png)
Detalle del ruteo, al tocar cómo se eligió el agente.
![Detalle del ruteo](prototipo/img/ruteo.png)
El router duda y ofrece opciones.
![Opciones cuando el router duda](prototipo/img/duda.png)
Respuesta del Taller, con el fragmento del manual y el aviso de moto ficticia.
![Respuesta del Taller](prototipo/img/taller.png)
En el celular se ve solo el chat. El historial y las fuentes se abren como paneles.
![Pantallas en el celular](prototipo/img/movil.png)
## Comparación con gráficos
Al comparar de 2 a 4 motos, el chat arma un panel con los mismos datos en tres vistas.
| Vista | Para qué sirve |
|---|---|
| Radar | Ver de un vistazo en qué se destaca cada una |
| Barras | Ver el valor real de la categoría elegida, con su unidad |
| Tabla | Consultar todos los datos y sus fuentes; también sirve para lectores de pantalla |
Panel de comparación, con valores de ejemplo.
![Panel de comparación](prototipo/img/comparar.png)
Cada categoría sale de datos concretos:
| Categoría | Con qué se calcula |
|---|---|
| Prestaciones | Potencia, torque y velocidad máxima |
| Autonomía | Tanque y consumo |
| Equipamiento | Una lista fija: ABS, control de tracción, pantalla y otros |
| Precio | Precio de referencia, con país, moneda y fecha |
| Liviandad | Peso en orden de marcha |
| Reventa | Se suma cuando haya una fuente confiable |
- El puntaje va de 0 a 100, con una escala fija por segmento. Así no cambia según contra qué moto se compare.
- Más afuera siempre es mejor: menos peso y menor precio suman más puntos.
- Si falta un dato, la categoría sale del radar y se avisa. Nunca se dibuja como cero.
- No hay una ganadora general. Se dice en qué gana cada una, y menos de 5 puntos de diferencia es un empate.
- Se puede ocultar una moto o tocar una categoría para ver sus barras. Con cuatro motos, se resalta una a la vez.
## Decisiones de UX
- Mostrar el trabajo con palabras simples: "Comparando fichas". El detalle técnico se abre a pedido.
- Poner cada cita junto al dato. Al tocarla, se abre el fragmento exacto.
- Marcar los datos en conflicto, viejos o faltantes. No esconderlos.
- Mostrar un aviso permanente si la moto o el manual son ficticios.
- Pedir modelo y año antes de responder sobre mantenimiento.
- Ofrecer preguntas de ejemplo cuando el chat está vacío.
- Elegir el agente junto al campo de texto. Automático es la opción inicial.
- Mostrar qué agente respondió y por qué, y permitir repetir la pregunta con otro.
- Si el router duda, ofrecer los agentes como botones.
- Si la pregunta no es sobre motos, decirlo en una línea y ofrecer preguntas de ejemplo.
- Abrir el detalle del ruteo en un pop-up: router usado, confianza, motivo y demora. Su diseño se define con el front.
- Mostrar la confianza como alta, media o baja hasta comprobar que el número es confiable.
- Permitir detener una respuesta y conservar lo que el usuario escribió si algo falla.
## Estados del mensaje
```
enviando → consultando agentes → escribiendo → completo
                  │                   │
                  └────► error ◄──────┘
                           │
                       reintentar
```
## Decisiones de UI
| Tema | Decisión |
|---|---|
| Estilo | Sobrio, con foco en la lectura y los datos |
| Color | Petróleo para navegar y rojo para la acción principal; verde y ámbar solo para estados |
| Tema | Claro y oscuro, según el sistema |
| Componentes | Tailwind CSS y shadcn/ui, adaptados al proyecto |
| Tablas en celular | Primera columna fija y desplazamiento horizontal |
| Accesibilidad | Objetivo WCAG 2.2 AA, teclado completo y foco visible |
Los estados nunca se distinguen solo por color. El lector de pantalla anuncia los cambios de estado y la respuesta final, no cada palabra que llega.
