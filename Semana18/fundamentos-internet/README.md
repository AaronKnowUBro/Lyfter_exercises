# Fundamentos de Internet

Análisis del recorrido que hace la información en la web: desde que se escribe una URL en el
navegador hasta que un servidor responde, pasando por DNS, HTTP, APIs y la comunicación entre
frontend y backend.

---

## 1. Del Cliente al Servidor

Lo que ocurre cuando se escribe `www.youtube.com` en la barra de direcciones y aparece un video
en pantalla, paso a paso.

### 1.1 El cliente (navegador) interpreta lo que se escribió

El navegador es el **cliente**: el programa que pide recursos y los presenta al usuario. Antes de
mandar nada a la red hace varias cosas:

1. **Decide si es una URL o una búsqueda.** Como `www.youtube.com` tiene forma de dominio, lo
   trata como dirección y no como término de búsqueda.
2. **Normaliza la URL.** Le agrega el esquema (`https://`) y el puerto implícito (443), quedando
   `https://www.youtube.com:443/`.
3. **Revisa la lista HSTS.** YouTube está precargado en la lista HSTS de los navegadores, así que
   aunque se hubiera escrito `http://`, el navegador fuerza HTTPS antes de salir a la red. Esto
   evita que la primera petición viaje en texto plano.
4. **Busca en sus cachés.** Antes de preguntarle a nadie revisa su propia caché de DNS, su caché
   de HTTP y las conexiones que ya tiene abiertas. Si algo sigue vigente, se ahorra pasos.

### 1.2 El papel del DNS

El navegador necesita una dirección IP, porque los routers de Internet no entienden nombres, solo
números. El **DNS (Domain Name System)** es el sistema distribuido que traduce
`www.youtube.com` a una IP. Es, en esencia, la agenda de contactos de Internet.

La resolución recorre varios niveles, y se detiene en el primero que tenga la respuesta en caché:

| Nivel | Quién es | Qué aporta |
|-------|----------|------------|
| Caché del navegador | El propio Chrome/Firefox | Respuestas de los últimos minutos |
| Caché del sistema operativo | Windows/macOS/Linux, más el archivo `hosts` | Respuestas de otras apps del equipo |
| Resolver recursivo | El DNS del ISP, o uno público como `8.8.8.8` / `1.1.1.1` | Hace el trabajo pesado de preguntar |
| Servidores raíz (`.`) | 13 grupos de servidores raíz | No saben la IP, pero indican quién maneja `.com` |
| Servidores TLD (`.com`) | Verisign, para `.com` | Indican los servidores autoritativos de `youtube.com` |
| Servidores autoritativos | Los DNS de Google | Devuelven la IP real (registro `A` para IPv4, `AAAA` para IPv6) |

El resolver va preguntando hacia abajo en esa jerarquía (consultas **iterativas**) y le devuelve
al cliente una sola respuesta ya resuelta (consulta **recursiva**). Cada respuesta trae un **TTL**
(time to live) que dice cuántos segundos se puede guardar en caché antes de volver a preguntar.

Las consultas DNS normalmente viajan sobre **UDP puerto 53**, porque es un protocolo ligero y sin
conexión: una pregunta, una respuesta. Si la respuesta es muy grande, se reintenta sobre TCP.
Hoy también existen DoH (DNS over HTTPS) y DoT (DNS over TLS), que cifran estas consultas para que
el ISP no pueda leer qué dominios se visitan.

### 1.3 Qué ocurre con la dirección IP

El DNS devuelve algo como `142.250.xxx.xxx`. Esa IP es la que realmente se usa para enrutar los
paquetes. Tres detalles importantes:

- **No hay una sola IP.** YouTube responde con IPs distintas según la ubicación geográfica del
  resolver. Eso es **GeoDNS** combinado con una **CDN**: a un usuario en Guatemala se le entrega
  la IP de un servidor cercano, no la de un datacenter en Estados Unidos. Menos distancia
  significa menos latencia.
- **La IP no identifica una sola máquina.** Normalmente apunta a un balanceador de carga que
  reparte las peticiones entre cientos de servidores detrás.
- **Con la IP se abre la conexión.** El navegador inicia una conexión **TCP** contra esa IP en el
  puerto 443, mediante el *three-way handshake*: `SYN` → `SYN-ACK` → `ACK`. Los paquetes atraviesan
  el router de la casa, la red del ISP y varios sistemas autónomos hasta llegar al destino. Para
  llegar hasta ahí se apoya en **NAT** (el router traduce la IP privada `192.168.x.x` a la IP
  pública) y en **ARP** (para saber a qué dirección MAC entregar el paquete en la red local).

### 1.4 HTTP y HTTPS entran en juego

Con la conexión TCP abierta, todavía no se puede pedir nada: primero hay que cifrarla.

**Handshake TLS.** El cliente y el servidor negocian la versión de TLS y el conjunto de cifrado.
El servidor envía su **certificado digital**, firmado por una Autoridad Certificadora (CA) en la
que el navegador ya confía. El navegador verifica que el certificado sea válido, que no haya
expirado y que el dominio coincida. Luego se acuerda una clave de sesión simétrica. A partir de
ese momento todo el tráfico va cifrado. La **S** de HTTPS es exactamente esto: HTTP metido dentro
de un túnel TLS. Sin esto, cualquiera en la misma red Wi-Fi podría leer la sesión.

**Petición HTTP.** Ya cifrado, el navegador manda una petición. HTTP es un protocolo de
**texto, sin estado y de petición/respuesta**:

```http
GET / HTTP/2
Host: www.youtube.com
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)
Accept: text/html,application/xhtml+xml
Accept-Language: es-GT,es;q=0.9
Cookie: VISITOR_INFO1_LIVE=...
```

La línea de inicio lleva el **método** (`GET`), la **ruta** (`/`) y la **versión**. Después vienen
los **headers**, que son metadatos: qué formatos acepta el cliente, en qué idioma, qué cookies
lleva. Que sea *sin estado* significa que el servidor no recuerda peticiones anteriores por sí
mismo; por eso se usan cookies y tokens para mantener la sesión.

### 1.5 Qué hace el servidor

Del lado del servidor pasa lo siguiente:

1. El **balanceador de carga** recibe la petición y la asigna a un servidor con capacidad libre.
2. El servidor web **enruta** la petición: decide qué código debe atenderla según la ruta.
3. La **lógica de aplicación** se ejecuta: identifica al usuario por su cookie o token, consulta
   las bases de datos para armar las recomendaciones, el historial y la lista de videos.
4. Se **construye la respuesta**: el HTML inicial de la página.
5. Se devuelve con un **código de estado** y sus headers:

```http
HTTP/2 200 OK
Content-Type: text/html; charset=utf-8
Content-Encoding: br
Cache-Control: private, max-age=0
```

Los códigos de estado se agrupan por familia: **2xx** éxito (`200 OK`, `201 Created`), **3xx**
redirección (`301`, `304 Not Modified`), **4xx** error del cliente (`400`, `401`, `403`,
`404 Not Found`), **5xx** error del servidor (`500`, `503`).

### 1.6 El navegador renderiza, y empieza la verdadera cascada

La primera respuesta es solo HTML. El navegador lo parsea y construye el **DOM**; al encontrar
referencias a CSS, JavaScript, fuentes e imágenes, dispara **decenas de peticiones nuevas**, cada
una con su propia resolución DNS (si es otro dominio) y su propia conexión. Con el CSS arma el
**CSSOM**, combina ambos en el árbol de renderizado, calcula posiciones (*layout*) y pinta
(*paint*).

Para el video en concreto:

- El reproductor pide los metadatos del video a una API interna de YouTube, que responde con
  **JSON**: las URLs de los distintos formatos y calidades disponibles.
- El video **no se descarga completo**. Se usa *streaming* adaptativo (DASH): el archivo está
  partido en segmentos de pocos segundos, y el reproductor va pidiendo el siguiente mientras
  reproduce el actual.
- El reproductor **mide el ancho de banda** en tiempo real y cambia de calidad entre segmentos.
  Por eso un video empieza borroso y mejora: así arranca más rápido en lugar de esperar.
- Los segmentos vienen de servidores de la CDN (`googlevideo.com`), no del mismo servidor que
  entregó el HTML.

### 1.7 Diagrama del recorrido

```
┌─────────────────┐
│     CLIENTE     │  Usuario escribe www.youtube.com
│   (navegador)   │
└────────┬────────┘
         │
         │  (0) ¿Está en caché del navegador / SO?  ── Sí ──► usa la IP guardada, salta al paso 5
         │                                            No
         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      RESOLUCIÓN DNS  (UDP puerto 53)                        │
│                                                                             │
│   ┌──────────────┐   (1) ¿IP de www.youtube.com?   ┌─────────────────────┐  │
│   │   Navegador  │ ────────────────────────────►   │  Resolver recursivo │  │
│   │              │ ◄────────────────────────────   │   (ISP / 8.8.8.8)   │  │
│   └──────────────┘   (4) IP: 142.250.xxx.xxx       └──────────┬──────────┘  │
│                                                               │             │
│                      (2) consultas iterativas ──►             │             │
│                                                               ▼             │
│                  ┌───────────┐   ┌───────────┐   ┌──────────────────────┐   │
│                  │ Raíz  (.) │──►│ TLD (.com)│──►│   Autoritativo       │   │
│                  │           │   │ Verisign  │   │  (DNS de Google)     │   │
│                  └───────────┘   └───────────┘   └──────────────────────┘   │
│                                            (3) registro A/AAAA  ──►         │
└─────────────────────────────────────────────────────────────────────────────┘
         │
         │  (5) Handshake TCP contra 142.250.xxx.xxx:443
         │      SYN ──► SYN-ACK ◄── ACK ──►
         │
         │  (6) Handshake TLS: certificado, validación por CA, clave de sesión
         │
         │  (7) GET / HTTP/2    Host: www.youtube.com    (cifrado dentro de TLS)
         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                                 SERVIDOR                                    │
│                                                                             │
│   ┌──────────────┐    ┌───────────────┐    ┌──────────┐    ┌─────────────┐  │
│   │ Balanceador  │───►│ Servidor web  │───►│  Lógica  │───►│ Base de     │  │
│   │  de carga    │    │  + enrutado   │    │   de     │    │ datos       │  │
│   └──────────────┘    └───────────────┘    │   app    │    └─────────────┘  │
│                                            └──────────┘                     │
└─────────────────────────────────────────────────────────────────────────────┘
         │
         │  (8) HTTP/2 200 OK   Content-Type: text/html   + cuerpo HTML
         ▼
┌─────────────────┐
│     CLIENTE     │  (9)  Parsea HTML ─► DOM
│   (navegador)   │       Parsea CSS  ─► CSSOM ─► render tree ─► layout ─► paint
│                 │
│                 │  (10) Dispara peticiones nuevas: CSS, JS, fuentes, imágenes
│                 │  (11) Pide metadatos del video a la API interna  ──► JSON
│                 │  (12) Pide segmentos de video a la CDN (googlevideo.com)
│                 │       y ajusta la calidad según el ancho de banda medido
└─────────────────┘
         │
         ▼
   🎬  El video aparece y se reproduce
```

---

## 2. Frontend y Backend en acción

Caso: una aplicación web para **agendar citas médicas**.

### 2.1 Qué corresponde al frontend

El frontend es todo lo que se ejecuta **en el navegador del paciente o de la recepcionista**. Es
la capa de presentación e interacción:

- La pantalla de inicio de sesión y el formulario de registro.
- El calendario que muestra los horarios disponibles de cada médico.
- El formulario para elegir especialidad, médico, fecha y hora.
- La validación inmediata de campos (que el correo tenga formato válido, que no se deje un campo
  vacío, que no se elija una fecha pasada).
- La lista de "Mis citas", con los botones de reagendar y cancelar.
- Los mensajes de confirmación y de error.
- El diseño responsivo, para que funcione igual en celular que en computadora.

El frontend **nunca** es la fuente de verdad. Muestra datos que le dio el backend y recoge la
intención del usuario, pero no decide nada definitivo.

### 2.2 Qué corresponde al backend

El backend corre **en el servidor** y es donde vive la lógica real y los datos:

- La base de datos con pacientes, médicos, especialidades, horarios y citas.
- La autenticación y la autorización: verificar la contraseña, emitir el token de sesión, y
  asegurar que un paciente solo pueda ver sus propias citas.
- **Las reglas de negocio**, que es lo crítico: que no se agenden dos citas en el mismo espacio
  (evitar el *doble booking*), que la cita caiga dentro del horario laboral del médico, que
  respete la duración de la consulta, que no se cancele con menos de X horas de anticipación.
- El envío de correos y mensajes de recordatorio.
- La generación de reportes para la clínica.
- El cifrado y resguardo de los datos clínicos, que son datos sensibles.

La distinción práctica: la validación del frontend es por **comodidad** del usuario, la del
backend es por **seguridad**. Cualquiera puede saltarse el frontend y mandar peticiones directo
al servidor con Postman, así que toda validación importante se repite en el backend.

### 2.3 Tres tecnologías para cada capa

| Capa | Tecnología | Para qué sirve en este proyecto |
|------|------------|---------------------------------|
| **Frontend** | **React** | Construir la interfaz por componentes reutilizables (`<Calendario />`, `<TarjetaCita />`) y re-renderizar solo lo que cambia |
| | **TailwindCSS** | Dar estilos y hacer el diseño responsivo sin escribir CSS desde cero |
| | **TypeScript** | Tipar los datos (`Cita`, `Medico`, `Paciente`) y detectar errores antes de ejecutar |
| **Backend** | **Node.js + Express** | Exponer la API REST y manejar las rutas de la aplicación |
| | **PostgreSQL** | Guardar los datos de forma relacional y transaccional; las transacciones son las que impiden el doble booking |
| | **JWT (JSON Web Tokens)** | Mantener la sesión del usuario sin guardar estado en el servidor |

Alternativas igual de válidas: Vue o Angular en el frontend; Django (Python), Spring Boot (Java) o
Laravel (PHP) en el backend; MySQL o MongoDB como base de datos.

### 2.4 Cómo se comunican frontend y backend

Son **dos programas separados**, que corren en máquinas distintas y están escritos muchas veces en
lenguajes distintos. Se comunican por una **API** sobre **HTTP**, intercambiando **JSON**.

**API (Application Programming Interface)** es el contrato: la lista de rutas que el backend
expone, qué espera recibir en cada una y qué devuelve. Funciona como el menú de un restaurante.
El cliente no entra a la cocina ni necesita saber cómo se cocina; solo pide del menú. Igual, el
frontend no sabe qué base de datos hay detrás, y el backend puede cambiarla sin que el frontend
se entere, mientras el contrato se respete.

**HTTP** es el medio de transporte, y **request/response** es el patrón: el frontend manda una
**petición (request)** y el backend devuelve una **respuesta (response)**. Siempre en ese orden,
siempre iniciado por el cliente, y el servidor no guarda memoria de la petición anterior (por eso
se manda el token en cada una).

Ejemplo concreto. El paciente llena el formulario y presiona "Agendar":

**Request** — lo que manda el frontend:

```http
POST /api/citas HTTP/1.1
Host: api.clinica.com
Content-Type: application/json
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

{
  "medicoId": 42,
  "pacienteId": 108,
  "especialidad": "cardiologia",
  "fechaHora": "2026-12-22T10:30:00-06:00",
  "motivo": "Control de presion arterial"
}
```

Las piezas: el **método** `POST` (crear algo nuevo), el **endpoint** `/api/citas`, el header
`Content-Type` que avisa que el cuerpo es JSON, el header `Authorization` que lleva el token para
que el backend sepa quién pide, y el **body** con los datos.

**Response** — lo que devuelve el backend si todo salió bien:

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /api/citas/5519

{
  "id": 5519,
  "estado": "confirmada",
  "medico": { "id": 42, "nombre": "Dra. Ana Morales", "especialidad": "cardiologia" },
  "fechaHora": "2026-12-22T10:30:00-06:00",
  "consultorio": "3-B"
}
```

El `201 Created` indica que el recurso se creó, y el frontend usa ese JSON para pintar la
confirmación en pantalla sin recargar la página.

**Response** — lo que devuelve si el horario ya estaba ocupado:

```http
HTTP/1.1 409 Conflict
Content-Type: application/json

{
  "error": "HORARIO_NO_DISPONIBLE",
  "mensaje": "La Dra. Morales ya tiene una cita a esa hora.",
  "alternativas": ["2026-12-22T11:00:00-06:00", "2026-12-22T15:30:00-06:00"]
}
```

El frontend lee el código `409` y, en vez de mostrar la confirmación, muestra el mensaje de error
con los horarios alternativos. La misma mecánica aplica al resto de operaciones:

| Acción del usuario | Request | Response esperada |
|--------------------|---------|-------------------|
| Ver horarios disponibles | `GET /api/medicos/42/disponibilidad?fecha=2026-12-22` | `200 OK` + lista de horas libres |
| Ver sus citas | `GET /api/citas?pacienteId=108` | `200 OK` + arreglo de citas |
| Reagendar | `PATCH /api/citas/5519` + nueva fecha | `200 OK` + cita actualizada |
| Cancelar | `DELETE /api/citas/5519` | `204 No Content` |
| Token vencido | cualquiera | `401 Unauthorized` |

---

## 3. REST vs SOAP vs GraphQL

| Tipo de API | Formato de datos usado | Nivel de flexibilidad | Dificultad de implementación | Uso actual (Alta / Media / Baja) |
|-------------|------------------------|------------------------|-------------------------------|-----------------------------------|
| REST        | JSON principalmente; admite XML, texto plano, binarios | Media — el **servidor** define la forma de cada respuesta. El cliente recibe el objeto completo, aunque solo necesite un campo | Baja — se apoya en HTTP puro (métodos y códigos de estado), funciona con cualquier lenguaje y herramienta, curva de aprendizaje corta | **Alta** |
| SOAP        | XML únicamente, dentro de un sobre (Envelope / Header / Body) | Baja — el contrato **WSDL** es rígido y lo fija el servidor; cambiarlo obliga a regenerar los clientes | Alta — WSDL, espacios de nombres, XML verboso, estándares WS-* (WS-Security, WS-AtomicTransaction) y herramientas pesadas | **Baja** (vigente en banca, seguros, salud, aerolíneas y sistemas legados) |
| GraphQL     | JSON como respuesta; la consulta se escribe en el lenguaje GraphQL | Alta — el **cliente** arma la consulta y pide exactamente los campos que quiere, incluso de varios recursos en una sola petición | Media-Alta — es simple de consumir pero exigente de servir: hay que definir el esquema y los resolvers, y controlar el problema N+1, el caché y la profundidad de las consultas | **Media** (en crecimiento) |

Resumen de la diferencia de fondo:

- **REST** organiza todo alrededor de **recursos** (`/citas`, `/medicos`) y usa los métodos HTTP
  como verbos. Sufre de *over-fetching* (traer campos de más) y *under-fetching* (necesitar
  varias peticiones para armar una pantalla).
- **SOAP** organiza todo alrededor de **operaciones** (`AgendarCita`, `CancelarCita`) y es un
  protocolo completo, no un estilo. Su ventaja real es la rigidez: contrato formal, transacciones
  distribuidas y seguridad a nivel de mensaje. Eso es justamente lo que un banco necesita.
- **GraphQL** expone **un solo endpoint** (`/graphql`) y mueve el control al cliente, que declara
  la forma exacta de la respuesta que quiere.

### ¿Cuál es más apropiada para una startup moderna? ¿Por qué?

Para una startup que desarrolla un **sistema de reservas en línea**, la opción más apropiada es
**REST**, y conviene dejar GraphQL como una posible evolución más adelante.

Las razones:

1. **Velocidad de desarrollo.** Una startup compite contra el tiempo y el dinero. REST se levanta
   con Express o FastAPI en horas, sin capa extra de esquemas ni resolvers. Esa diferencia de
   semanas importa cuando todavía se está validando si el producto le sirve a alguien.
2. **Contratación y curva de aprendizaje.** Prácticamente cualquier desarrollador sabe REST. Con
   GraphQL el equipo es más chico y más caro, y con SOAP hoy casi no se encuentra gente.
3. **Las reservas encajan naturalmente en recursos.** `/reservas`, `/disponibilidad`,
   `/usuarios` modelan el dominio sin esfuerzo, y los métodos HTTP cubren las operaciones:
   `POST` para reservar, `GET` para consultar, `PATCH` para reagendar, `DELETE` para cancelar.
4. **El ecosistema completo ya es REST.** Pasarelas de pago como Stripe, envío de correos,
   notificaciones push y mapas exponen APIs REST. Mantener el mismo estilo evita traducir entre
   paradigmas.
5. **Infraestructura gratis.** El caché de HTTP, los CDN, los balanceadores y los códigos de
   estado funcionan de forma nativa con REST. En GraphQL todo va por `POST` a un solo endpoint,
   así que ese caché hay que implementarlo a mano.
6. **Depuración sencilla.** Con Postman o el navegador se prueba cualquier endpoint al instante,
   y los logs se leen sin herramientas especiales.

**Por qué no las otras dos.** SOAP queda descartado de entrada: su verbosidad XML, su contrato
WSDL y su stack de estándares son peso muerto para un equipo pequeño, y su única ventaja real —
transacciones distribuidas y seguridad a nivel de mensaje — no hace falta en un sistema de
reservas. GraphQL no es mala opción y de hecho resuelve bien el caso de una app móvil que quiere
armar una pantalla completa en una sola petición; el problema es que **su costo llega antes que
su beneficio**: hay que montar el esquema, escribir los resolvers, resolver el problema N+1 y
limitar la profundidad de las consultas para que nadie tumbe el servidor con una consulta anidada.
Esa inversión se paga cuando ya hay varios clientes distintos consumiendo la misma API. Antes de
eso, es complejidad sin retorno.

**La recomendación práctica:** arrancar con REST bien diseñado, y si más adelante aparecen varias
aplicaciones cliente con necesidades de datos muy distintas, montar GraphQL como una capa encima
de los servicios que ya existen. Es un camino que muchas empresas recorrieron en ese orden, y no
al revés.

---

## 4. Explorando APIs con Postman

### 4.1 Selección de la API

- **Nombre de la API:** restful-api.dev (Objects API)
- **URL base:** `https://api.restful-api.dev`
- **Documentación:** https://restful-api.dev/
- **Autenticación:** ninguna. No requiere token ni registro.
- **Descripción:** API REST pública y gratuita pensada para pruebas y prototipos. Expone una
  colección de **objetos** (dispositivos electrónicos: teléfonos, laptops, monitores), donde cada
  objeto tiene un `id`, un `name` y un campo `data` de forma libre con sus atributos. Su valor
  para esta actividad es que **soporta el ciclo CRUD completo y además persiste los cambios de
  verdad**: lo que se crea con `POST` se puede consultar después con `GET`, modificar con `PUT` o
  `PATCH` y borrar con `DELETE`. Muchas APIs públicas de prueba solo simulan la escritura y
  devuelven una respuesta falsa sin guardar nada; PokéAPI, por ejemplo, es de solo lectura y
  rechaza cualquier método que no sea `GET`. Por eso se eligió esta: permite comprobar
  empíricamente la diferencia entre los métodos HTTP en vez de solo leer sobre ella.

Endpoints utilizados:

| Método | Endpoint | Operación |
|--------|----------|-----------|
| GET | `/objects` | Listar todos los objetos |
| GET | `/objects?id=3&id=5` | Listar objetos filtrados por id |
| GET | `/objects/{id}` | Obtener el detalle de un objeto |
| POST | `/objects` | Crear un objeto nuevo |
| PUT | `/objects/{id}` | Reemplazar un objeto completo |
| PATCH | `/objects/{id}` | Modificar parcialmente un objeto |
| DELETE | `/objects/{id}` | Eliminar un objeto |

### 4.2 Configuración en Postman

- **Nombre de la colección:** `restful-api.dev - Objects API`
- **Archivo exportado:** [`postman/coleccion-restful-api-dev.postman_collection.json`](postman/coleccion-restful-api-dev.postman_collection.json)
- **Environment exportado:** [`postman/environment-restful-api-dev.postman_environment.json`](postman/environment-restful-api-dev.postman_environment.json)

**Variables configuradas en el Environment**

Como la API no usa token, las variables sirven para no repetir valores y para encadenar las
peticiones entre sí:

| Variable | Valor inicial | Para qué sirve |
|----------|---------------|----------------|
| `baseUrl` | `https://api.restful-api.dev` | Centraliza el host. Si cambiara el dominio, se corrige en un solo lugar en vez de en siete peticiones |
| `objectId` | `7` | Id del objeto que se consulta en el GET de detalle |
| `nuevoObjectId` | *(vacío)* | Se llena **automáticamente** con el id que devuelve el `POST`, y lo reutilizan el `PUT`, el `PATCH` y el `DELETE` |

La variable `nuevoObjectId` se guarda sola gracias a un script en la pestaña **Tests** del POST:

```javascript
const res = pm.response.json();
pm.environment.set("nuevoObjectId", res.id);

pm.test("Status code es 200", function () {
    pm.response.to.have.status(200);
});
pm.test("La respuesta trae un id", function () {
    pm.expect(res.id).to.be.a("string");
});
```

Esto resuelve un problema práctico: el id que genera la API es un hash largo
(`ff808181a2289a8e01a28bd8dce37879`), imposible de copiar a mano sin equivocarse.

**Solicitudes agregadas:** 7 en total, organizadas en dos carpetas.

- **GET**
  - `GET - Listar todos los objetos` → `{{baseUrl}}/objects`
  - `GET - Listar objetos por id` → `{{baseUrl}}/objects?id=3&id=5`
  - `GET - Detalle de un objeto` → `{{baseUrl}}/objects/{{objectId}}`
- **POST**
  - `POST - Crear objeto` → `{{baseUrl}}/objects`
- **PUT / PATCH / DELETE**
  - `PUT - Reemplazar objeto` → `{{baseUrl}}/objects/{{nuevoObjectId}}`
  - `PATCH - Actualizar parcialmente` → `{{baseUrl}}/objects/{{nuevoObjectId}}`
  - `DELETE - Eliminar objeto` → `{{baseUrl}}/objects/{{nuevoObjectId}}`
  - `GET - Verificar eliminacion (404)` → `{{baseUrl}}/objects/{{nuevoObjectId}}`

Para reproducirlo: importar los dos archivos `.json` de la carpeta `postman/`, seleccionar el
environment en la esquina superior derecha y ejecutar las peticiones en el orden listado (el
POST debe correr antes que PUT, PATCH y DELETE, porque las tres dependen de la variable que el
POST deja guardada).

### 4.3 Ejecución y análisis

Resultados obtenidos al ejecutar la colección completa:

| # | Solicitud | Método | Endpoint | Código de estado | Notas |
|---|-----------|--------|----------|-------------------|-------|
| 1 | Listar todos los objetos | GET | `/objects` | **200 OK** | Devuelve un arreglo con 13 objetos. `Content-Type: application/json;charset=UTF-8` |
| 2 | Listar objetos por id | GET | `/objects?id=3&id=5` | **200 OK** | Arreglo con solo 2 elementos. El mismo parámetro `id` se repite para pedir varios |
| 3 | Detalle de un objeto | GET | `/objects/7` | **200 OK** | Devuelve un objeto único, no un arreglo. Nótese el cambio de forma en la respuesta |
| 4 | Crear objeto | POST | `/objects` | **200 OK** | Devuelve el objeto creado con su `id` generado y un campo `createdAt`. Requiere el header `Content-Type: application/json` |
| 5 | Reemplazar objeto | PUT | `/objects/{id}` | **200 OK** | El objeto queda reemplazado por completo. Aparece `updatedAt` y desaparece `createdAt` |
| 6 | Actualizar parcialmente | PATCH | `/objects/{id}` | **200 OK** | Solo se mandó `name` y los demás campos se conservaron intactos |
| 7 | Eliminar objeto | DELETE | `/objects/{id}` | **200 OK** | Devuelve un mensaje de confirmación en JSON |
| 8 | Verificar eliminación | GET | `/objects/{id}` | **404 Not Found** | Confirma que el borrado fue real. El cuerpo trae un campo `error` |

**Headers relevantes observados**

En la **petición** (los que había que configurar):

- `Content-Type: application/json` — obligatorio en POST, PUT y PATCH. Sin él la API no sabe cómo
  interpretar el cuerpo y responde con error. En los GET no hace falta, porque no llevan cuerpo.
- `Authorization` — **no aplica** en esta API, porque es de acceso público. En una API con token
  aquí iría `Bearer {{token}}`, con el token guardado en el Environment.

En la **respuesta** (los que devolvió el servidor):

- `Content-Type: application/json;charset=UTF-8` — confirma que el cuerpo es JSON, que es lo que
  hace que Postman lo muestre formateado y coloreado.
- `Cache-Control: no-cache, no-store, max-age=0, must-revalidate` junto con `Pragma: no-cache` y
  `Expires: 0` — la API pide explícitamente que no se guarde en caché, lógico para datos que
  cambian con cada escritura.

**Observación importante sobre los códigos de estado**

El `POST` devolvió **200 OK** y no **201 Created**. Por convención REST, al crear un recurso
debería responderse `201` junto con un header `Location` apuntando al recurso nuevo. Que esta API
devuelva `200` es una **desviación de la convención**, no un error: HTTP define el significado de
cada código, pero no obliga a nadie a usarlos correctamente. Es un recordatorio útil de que "ser
REST" es un estilo arquitectónico con grados de cumplimiento, y de que siempre hay que verificar
el comportamiento real de una API contra su documentación en lugar de asumirlo.

### 4.4 Explicación técnica

#### GET - Listar todos los objetos

- **Método HTTP:** `GET` — pide datos sin modificar nada. Es **seguro** (no cambia el estado del
  servidor) e **idempotente** (repetirlo da el mismo resultado).
- **Endpoint:** `{{baseUrl}}/objects`
- **Parámetros / body:** ninguno. Los GET no llevan cuerpo.
- **Descripción de la respuesta:** `200 OK` con un arreglo JSON de 13 objetos. Cada elemento trae
  `id`, `name` y `data`. El campo `data` es de forma libre: en unos objetos tiene `color` y
  `capacity`, en otros `price` y `year`, y en algunos es `null`. Esa flexibilidad es cómoda para
  el servidor, pero obliga al cliente a validar antes de leer, porque no puede confiar en que un
  campo exista.

```json
[
  {
    "id": "1",
    "name": "Google Pixel 6 Pro",
    "data": { "color": "Cloudy White", "capacity": "128 GB" }
  },
  {
    "id": "2",
    "name": "Apple iPhone 12 Mini, 256GB, Blue",
    "data": null
  },
  {
    "id": "3",
    "name": "Apple iPhone 12 Pro Max",
    "data": { "color": "Cloudy White", "capacity GB": 512 }
  }
]
```

#### GET - Listar objetos por id

- **Método HTTP:** `GET`
- **Endpoint:** `{{baseUrl}}/objects?id=3&id=5`
- **Parámetros / body:** parámetros de consulta (*query params*), después del `?`. El mismo
  nombre `id` se repite para pedir varios recursos a la vez. Van en la URL y no en el cuerpo,
  precisamente porque un GET no tiene cuerpo.
- **Descripción de la respuesta:** `200 OK` con un arreglo de solo los 2 objetos solicitados.

```json
[
  {
    "id": "3",
    "name": "Apple iPhone 12 Pro Max",
    "data": { "color": "Cloudy White", "capacity GB": 512 }
  },
  {
    "id": "5",
    "name": "Samsung Galaxy Z Fold2",
    "data": { "color": "Brown", "price": 689.99 }
  }
]
```

#### GET - Detalle de un objeto

- **Método HTTP:** `GET`
- **Endpoint:** `{{baseUrl}}/objects/{{objectId}}` → `https://api.restful-api.dev/objects/7`
- **Parámetros / body:** el id va como **parámetro de ruta** (*path param*), formando parte de la
  dirección del recurso. Diferencia conceptual con el caso anterior: el path param **identifica**
  un recurso, el query param **filtra** una colección.
- **Descripción de la respuesta:** `200 OK` con **un objeto**, no un arreglo. El cambio de forma
  entre `/objects` y `/objects/7` es característico de REST: cada URL representa un recurso
  distinto, y una colección y un elemento son recursos distintos.

```json
{
  "id": "7",
  "name": "Apple MacBook Pro 16",
  "data": {
    "year": 2019,
    "price": 1849.99,
    "CPU model": "Intel Core i9",
    "Hard disk size": "1 TB"
  }
}
```

#### POST - Crear objeto

- **Método HTTP:** `POST` — crea un recurso nuevo. **No es idempotente**: ejecutarlo tres veces
  crea tres objetos distintos, cada uno con su propio id. Por eso un formulario de pago nunca
  debe reenviarse a ciegas.
- **Endpoint:** `{{baseUrl}}/objects`
- **Parámetros / body:** cuerpo en formato JSON (`raw` → `JSON` en Postman), con el header
  `Content-Type: application/json`:

```json
{
  "name": "Monitor de signos vitales MedTrack X1",
  "data": {
    "marca": "MedTrack",
    "año": 2026,
    "precio": 1899.99,
    "conectividad": "Wi-Fi"
  }
}
```

- **Descripción de la respuesta:** `200 OK` (aunque la convención pediría `201 Created`). Devuelve
  el objeto creado **más dos cosas que el cliente no mandó**: el `id` que generó el servidor y la
  marca de tiempo `createdAt`. Que el servidor asigne el id es lo normal: evita colisiones y no se
  le puede confiar al cliente.

```json
{
  "id": "ff808181a2289a8e01a28bd8dce37879",
  "name": "Monitor de signos vitales MedTrack X1",
  "createdAt": 1797642575075,
  "data": {
    "marca": "MedTrack",
    "año": 2026,
    "precio": 1899.99,
    "conectividad": "Wi-Fi"
  }
}
```

#### PUT - Reemplazar objeto

- **Método HTTP:** `PUT` — **reemplaza el recurso completo**. Es idempotente: mandarlo tres veces
  con el mismo cuerpo deja el recurso igual que si se mandara una sola vez.
- **Endpoint:** `{{baseUrl}}/objects/{{nuevoObjectId}}`
- **Parámetros / body:** el objeto **entero**, no solo lo que cambia. Si se omite un campo, se
  pierde: eso es exactamente lo que significa "reemplazar".

```json
{
  "name": "Monitor de signos vitales MedTrack X2",
  "data": {
    "marca": "MedTrack",
    "año": 2026,
    "precio": 2150.00,
    "conectividad": "Wi-Fi + Bluetooth"
  }
}
```

- **Descripción de la respuesta:** `200 OK` con el objeto ya actualizado. Aparece `updatedAt` y
  **desaparece `createdAt`**, lo cual es coherente con la semántica de reemplazo total.

```json
{
  "id": "ff808181a2289a8e01a28bd8dce37879",
  "name": "Monitor de signos vitales MedTrack X2",
  "updatedAt": 1797642575943,
  "data": {
    "marca": "MedTrack",
    "año": 2026,
    "precio": 2150,
    "conectividad": "Wi-Fi + Bluetooth"
  }
}
```

Detalle curioso: se envió `2150.00` y la API devolvió `2150`. JSON no distingue decimales de
enteros, solo tiene el tipo `number`, así que el `.00` se pierde en la serialización. Es la razón
por la que los montos de dinero se suelen manejar como enteros en centavos o como cadenas de
texto.

#### PATCH - Actualizar parcialmente

- **Método HTTP:** `PATCH` — modifica **solo los campos enviados** y deja el resto intacto.
- **Endpoint:** `{{baseUrl}}/objects/{{nuevoObjectId}}`
- **Parámetros / body:** únicamente el campo que se quiere cambiar:

```json
{
  "name": "Monitor MedTrack X2 (demo clinica)"
}
```

- **Descripción de la respuesta:** `200 OK`. Se mandó solo `name`, pero la respuesta devuelve
  **todo el objeto con `data` completo e intacto**. Comparado con el PUT anterior, esta es la
  diferencia entre los dos métodos, y se comprueba a simple vista:

```json
{
  "id": "ff808181a2289a8e01a28bd8dce37879",
  "name": "Monitor MedTrack X2 (demo clinica)",
  "updatedAt": 1797642576789,
  "data": {
    "marca": "MedTrack",
    "año": 2026,
    "precio": 2150,
    "conectividad": "Wi-Fi + Bluetooth"
  }
}
```

#### DELETE - Eliminar objeto

- **Método HTTP:** `DELETE` — elimina el recurso. Es idempotente en cuanto al estado final: una
  vez borrado, sigue borrado (aunque el segundo intento responda `404`).
- **Endpoint:** `{{baseUrl}}/objects/{{nuevoObjectId}}`
- **Parámetros / body:** ninguno. El recurso queda identificado por la URL.
- **Descripción de la respuesta:** `200 OK` con un mensaje de confirmación. Otras APIs responden
  `204 No Content`, es decir, sin cuerpo.

```json
{
  "message": "Object with id = ff808181a2289a8e01a28bd8dce37879 has been deleted."
}
```

#### GET - Verificar eliminación (404)

- **Método HTTP:** `GET`
- **Endpoint:** `{{baseUrl}}/objects/{{nuevoObjectId}}`
- **Parámetros / body:** ninguno.
- **Descripción de la respuesta:** **`404 Not Found`**. Esta petición se agregó a propósito para
  comprobar que el borrado fue real y no solo un mensaje de cortesía. El `404` es la prueba. Vale
  la pena notar que el cuerpo **sí trae contenido** pese a ser un error: un JSON con un campo
  `error` explicando qué pasó. Un código 4xx no significa "respuesta vacía", significa "el cliente
  pidió algo que no se pudo cumplir", y una API bien hecha explica el motivo.

```json
{
  "error": "Object with id=ff808181a2289a8e01a28bd8dce37879 was not found."
}
```

### ¿Qué aprendiste del proceso?

Ver el ciclo CRUD completo ejecutándose contra una API real aclaró varias cosas que leídas en
abstracto suenan iguales:

1. **La diferencia entre PUT y PATCH se entiende al verla, no al leerla.** La definición "PUT
   reemplaza, PATCH modifica" es fácil de memorizar y fácil de olvidar. Mandar un PATCH con un
   solo campo y ver que `data` seguía completo, después de que el PUT había exigido el objeto
   entero, lo deja claro de una vez.
2. **La idempotencia tiene consecuencias prácticas.** Que `POST` no sea idempotente y `PUT` sí no
   es trivia académica: explica por qué el navegador advierte antes de reenviar un formulario y
   por qué un reintento automático de red puede duplicar un cobro.
3. **El código de estado es información independiente del cuerpo.** El `404` del último GET
   traía un cuerpo JSON perfectamente formado. Hay que leer **las dos cosas**: el código dice si
   la operación funcionó, el cuerpo dice qué pasó exactamente.
4. **Las convenciones son convenciones, no reglas.** Que el POST devolviera `200` en vez de `201`
   fue el hallazgo más útil. Obliga a verificar el comportamiento real de cada API en lugar de
   asumir que cumple el estándar al pie de la letra.
5. **Las variables de entorno dejaron de ser un detalle de comodidad.** Al principio parecían algo
   cosmético, hasta que el POST devolvió un id de 32 caracteres hexadecimales. Guardarlo
   automáticamente en `nuevoObjectId` desde el script de Tests convirtió tres peticiones
   dependientes en algo ejecutable de corrido. Es, en pequeño, la misma idea de los pipelines de
   pruebas automatizadas.
6. **Los tipos de JSON tienen bordes.** El `2150.00` que volvió como `2150` es un recordatorio
   concreto de por qué el dinero no se guarda como número de punto flotante.

### 4.5 Reflexión final

Lo que más cambió mi forma de ver las APIs fue entender que son, ante todo, **un contrato entre
dos programas que no se conocen entre sí**. El frontend no sabe en qué lenguaje está escrito el
backend, qué base de datos usa ni en qué servidor corre; solo conoce las rutas disponibles, qué
debe mandar y qué va a recibir. Esa separación es lo que permite que un equipo reescriba el
backend completo sin tocar una línea del frontend, o que una misma API alimente a la vez una web,
una app de Android y el sistema interno de una empresa. Trabajar directamente contra los endpoints
también dejó claro que HTTP no es un detalle de plomería que se pueda ignorar: el método elegido
comunica la intención de la operación, el código de estado comunica el resultado, y los headers
comunican el formato y la identidad de quien pide. Son tres canales de información distintos que
viajan en la misma petición, y usarlos bien es gran parte de lo que distingue una API bien
diseñada de una que simplemente funciona.

Postman fue lo que hizo visible esa comunicación. Normalmente el intercambio entre cliente y
servidor pasa escondido detrás de una interfaz: uno presiona un botón y aparece un resultado, sin
ver nada de lo que ocurrió en medio. Postman quita esa capa y deja ver la petición tal como sale y
la respuesta tal como llega, con su método, su URL, sus headers, su cuerpo, su código de estado y
hasta el tiempo que tardó. Poder construir cada petición a mano, cambiar un header y observar cómo
cambia la respuesta, convirtió conceptos abstractos en algo que se puede manipular y comprobar.
Dos cosas en particular pasaron de ser teoría a ser herramientas concretas: las **variables de
entorno**, que permiten encadenar peticiones guardando automáticamente el resultado de una para
usarlo en la siguiente, y los **scripts de Tests**, que convierten una verificación manual en una
automática. Ahí se ve que Postman no es solo un visor de peticiones, sino el puente natural hacia
las pruebas automatizadas de una API: lo que hoy se corre a mano para entender cómo funciona algo,
mañana se corre solo cada vez que alguien modifica el código.
