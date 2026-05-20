# Wallet segura de metodos de pago

Desarrolle esta aplicacion como solucion para la prueba tecnica de una wallet segura de metodos de pago. El objetivo fue construir una aplicacion web donde una persona pueda crear una cuenta, iniciar sesion y administrar sus metodos de pago cuidando seguridad, privacidad, validaciones, trazabilidad y facilidad de revision.

El proyecto esta separado en backend y frontend:

- `backend/`: API REST con Python, FastAPI, SQLAlchemy y SQLite.
- `frontend/`: aplicacion web con JavaScript, React y Vite.

Mi criterio principal fue dejar las reglas sensibles en el backend. El frontend permite operar la wallet, pero no recibe identificadores completos de tarjetas, cuentas o CLABE.

## Alcance implementado

La aplicacion permite:

- Registrar usuarios.
- Iniciar sesion.
- Cerrar sesion.
- Consultar el perfil del usuario autenticado.
- Registrar metodos de pago.
- Listar metodos de pago del usuario autenticado.
- Consultar el detalle de un metodo de pago.
- Desactivar metodos de pago mediante soft delete.
- Prevenir registros duplicados.
- Registrar trazabilidad de operaciones relevantes.
- Consultar actividad reciente del usuario autenticado.
- Consultar un resumen de seguridad.
- Filtrar por estatus y tipo de metodo.
- Usar paginacion simple en el listado.
- Detectar red, pais y banco emisor de tarjetas usando BIN/IIN local.

Tambien agregue screenshots del flujo principal, pruebas automatizadas, archivo `.env.example`, script SQL de referencia y una documentacion mas detallada dentro de este README para que el proyecto pueda evaluarse sin una explicacion adicional.

## Inicio rapido

### 1. Configurar variables

Desde la raiz del proyecto:

```bash
cp .env.example .env
```

Para una prueba local se puede usar la configuracion incluida. El backend lee `.env` desde la raiz o desde `backend/.env`.

### 2. Levantar backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verificar:

```bash
curl http://localhost:8000/health
```

Respuesta esperada:

```json
{"status":"ok"}
```

La documentacion OpenAPI queda en:

```text
http://localhost:8000/docs
```

### 3. Levantar frontend

En otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Abrir:

```text
http://localhost:5173
```

### 4. Ejecutar pruebas

```bash
cd backend
pytest
```

Resultado verificado:

```text
5 passed
```

## Tecnologias usadas y como las aplique

### Python

Use Python para todo el backend porque era un requisito de la prueba y porque permite construir APIs mantenibles con buena separacion de responsabilidades.

Lo aplique en:

- `backend/app/main.py`: inicializacion de FastAPI, CORS y routers.
- `backend/app/api/`: rutas HTTP.
- `backend/app/models/`: modelos SQLAlchemy.
- `backend/app/schemas.py`: validaciones y contratos de entrada/salida.
- `backend/app/core/security.py`: JWT, bcrypt, Fernet, HMAC y enmascarado.
- `backend/app/services/`: logica de apoyo como auditoria y deteccion de tarjeta.

### FastAPI

Use FastAPI para exponer la API REST y aprovechar validacion automatica, documentacion OpenAPI y dependencias.

Endpoints principales:

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/users/me`
- `GET /api/payment-methods`
- `POST /api/payment-methods`
- `GET /api/payment-methods/{id}`
- `DELETE /api/payment-methods/{id}`
- `GET /api/audit-logs/me`
- `GET /api/security/me`
- `POST /api/payment-methods/detect-card`

Use `Depends` para resolver la sesion de base de datos y el usuario autenticado. En las rutas privadas valido el token con `get_current_user` antes de ejecutar la operacion.

La documentacion interactiva queda disponible en:

```text
http://localhost:8000/docs
```

### SQLAlchemy

Use SQLAlchemy como ORM para modelar tablas y consultas SQL desde Python.

Modelos principales:

- `User`: tabla `users`.
- `PaymentMethod`: tabla `payment_methods`.
- `AuditLog`: tabla `audit_logs`.

Tambien lo use para asegurar que las consultas siempre esten filtradas por usuario autenticado. Por ejemplo, al listar metodos de pago se filtra por:

```text
PaymentMethod.user_id == current_user.id
```

Esto evita que un usuario pueda ver o modificar metodos de otro usuario.

### SQLite

Use SQLite como base SQL local para facilitar la evaluacion. No requiere instalar un motor externo y permite levantar el proyecto rapidamente.

Configuracion por defecto:

```text
DATABASE_URL=sqlite:///./wallet.db
```

La aplicacion crea las tablas al arrancar. Ademas, inclui el script:

```text
backend/scripts/schema.sql
```

Ese archivo deja explicito el diseno de base de datos, indices y restricciones. Si el proyecto creciera, cambiaria a PostgreSQL ajustando `DATABASE_URL` y agregaria migraciones con Alembic.

### Pydantic

Use Pydantic para validar entradas y controlar lo que devuelve la API.

Ejemplos:

- `UserCreate`: valida email, nombre y password minimo.
- `UserLogin`: valida credenciales de login.
- `PaymentMethodCreate`: valida tipo, alias, institucion, moneda e identificador.
- `PaymentMethodOut`: define la respuesta segura del metodo de pago.
- `PaymentMethodListOut`: devuelve `items`, `total`, `skip` y `limit`.

Una decision importante fue no devolver el identificador real al frontend. La respuesta solo incluye:

```text
masked_identifier
```

Ejemplo:

```text
**** **** **** 1111
```

### python-jose

Use `python-jose` para generar y validar JWT.

Lo aplique en:

- `create_access_token`, dentro de `backend/app/core/security.py`.
- `get_current_user`, dentro de `backend/app/api/deps.py`.

Cuando el usuario se registra o inicia sesion, genero un token con el id del usuario en `sub`. En cada endpoint protegido el frontend envia:

```text
Authorization: Bearer <token>
```

Si el token es valido, el backend obtiene el usuario desde base de datos. Si no es valido, responde `401 Unauthorized`.

### passlib + bcrypt

Use `passlib` con `bcrypt` para proteger passwords.

Lo aplique en:

- `hash_password`: al registrar usuario.
- `verify_password`: al iniciar sesion.

El password nunca se guarda en texto plano:

```text
password -> bcrypt hash -> users.password_hash
```

### cryptography/Fernet

Use Fernet para cifrar el identificador sensible del metodo de pago antes de guardarlo.

Lo aplique en:

- `encrypt_value`, dentro de `backend/app/core/security.py`.
- Campo `identifier_encrypted`, dentro de `payment_methods`.

El backend recibe el identificador, lo normaliza y lo cifra. Ese valor cifrado no se devuelve al frontend.

### HMAC-SHA256

Ademas del cifrado, use HMAC-SHA256 para prevenir duplicados sin comparar informacion sensible en claro.

Flujo:

```text
identificador normalizado + FINGERPRINT_SECRET -> identifier_fingerprint
```

Esto es necesario porque Fernet genera cifrados diferentes aunque el valor original sea el mismo. Por eso no conviene detectar duplicados comparando `identifier_encrypted`.

La prevencion de duplicados queda protegida en dos niveles:

- Regla de aplicacion antes de crear el metodo.
- Restriccion unica en base de datos:

```text
user_id + method_type + identifier_fingerprint
```

Si se detecta duplicado, la API responde `409 Conflict`.

### pytest + TestClient

Use `pytest` y `TestClient` para automatizar pruebas del backend.

Archivo:

```text
backend/tests/test_auth_payments.py
```

Las pruebas validan registro, login, perfil, alta, listado, detalle, duplicados, soft delete, auditoria, validaciones y que un usuario no pueda consultar metodos de otro usuario.

### JavaScript, React y Vite

Use JavaScript con React para el frontend.

Archivos principales:

- `frontend/src/App.jsx`: pantallas y flujo principal.
- `frontend/src/api.js`: cliente HTTP centralizado.
- `frontend/src/main.jsx`: entrada de React.
- `frontend/src/styles.css`: estilos.

Use Vite para levantar el frontend durante desarrollo y generar build:

```bash
npm run dev
npm run build
```

### lucide-react

Use `lucide-react` para iconos en acciones y secciones. No afecta el negocio, pero mejora claridad en botones como guardar, ver detalle, desactivar, seguridad y actividad.

## Arquitectura

```text
Usuario
  |
  v
React / Vite
  |
  | HTTP + JWT Bearer
  v
FastAPI
  |
  +-- Validaciones con Pydantic
  +-- Autenticacion JWT
  +-- Hash de passwords con bcrypt
  +-- Cifrado de identificadores sensibles con Fernet
  +-- Huella HMAC para duplicados
  +-- Auditoria de operaciones relevantes
  +-- Deteccion local de BIN/IIN
  |
  v
SQLAlchemy
  |
  v
SQLite
```

Decidi mantener una arquitectura simple, pero separada por capas. Para el alcance de esta prueba, me parecio mas importante que el proyecto fuera facil de revisar, ejecutar y mantener.

## Estructura del proyecto

```text
backend/
  app/
    api/
      auth.py              # Registro, login y logout
      users.py             # Perfil del usuario autenticado
      payment_methods.py   # Alta, listado, detalle, desactivacion y deteccion
      audit_logs.py        # Actividad reciente
      security.py          # Resumen de seguridad
      deps.py              # Dependencias compartidas
    core/
      config.py            # Configuracion por ambiente
      security.py          # JWT, bcrypt, Fernet, HMAC y enmascarado
    models/
      user.py              # Modelo de usuarios
      payment_method.py    # Modelo de metodos de pago
      audit_log.py         # Modelo de auditoria
    services/
      audit.py             # Escritura de trazabilidad
      card_detection.py    # Deteccion local de red, pais y banco
    database.py            # Conexion SQLAlchemy
    schemas.py             # Validaciones y respuestas
    main.py                # Entrada de FastAPI
  scripts/
    schema.sql             # Script SQL de referencia
  tests/
    test_auth_payments.py  # Pruebas automatizadas

docs/
  screenshots/
    detailed/              # Capturas detalladas del flujo

frontend/
  src/
    App.jsx                # Flujo principal de la interfaz
    api.js                 # Cliente HTTP
    main.jsx               # Entrada de React
    styles.css             # Estilos
```

## Modelo de datos

### Tabla `users`

Guarda los usuarios registrados:

- `id`
- `email`
- `full_name`
- `password_hash`
- `created_at`
- `updated_at`

No guardo passwords en claro.

### Tabla `payment_methods`

Guarda los metodos de pago del usuario:

- `id`
- `user_id`
- `method_type`
- `alias`
- `institution`
- `currency`
- `identifier_encrypted`
- `identifier_fingerprint`
- `identifier_last4`
- `card_brand`
- `issuer_country`
- `detected_institution`
- `status`
- `created_at`
- `updated_at`
- `deactivated_at`

La restriccion unica para prevenir duplicados es:

```text
user_id + method_type + identifier_fingerprint
```

### Tabla `audit_logs`

Guarda trazabilidad:

- `id`
- `user_id`
- `action`
- `entity`
- `entity_id`
- `ip_address`
- `user_agent`
- `metadata_json`
- `created_at`

Registro eventos como registro, login, logout, creacion de metodo, consulta, listado, duplicado bloqueado y desactivacion.

## Seguridad y privacidad

El punto mas importante de esta prueba es el manejo responsable de informacion sensible. Por eso implemente varias medidas:

- Los passwords se almacenan con bcrypt.
- El identificador del metodo de pago se cifra antes de guardarse.
- La API no devuelve el identificador completo.
- El frontend solo muestra una version enmascarada.
- Para prevenir duplicados uso una huella HMAC-SHA256 del identificador normalizado.
- La eliminacion se maneja como soft delete.
- Las operaciones relevantes generan registros en `audit_logs`.
- Las consultas de metodos siempre se filtran por el usuario autenticado.
- La metadata de auditoria no guarda el identificador completo.

Ejemplo de identificador enmascarado:

```text
**** **** **** 1111
```

## Validaciones

Las validaciones principales estan en `backend/app/schemas.py`.

Reglas aplicadas:

- Email valido en registro y login.
- Password minimo de 8 caracteres.
- Alias e institucion obligatorios.
- Moneda normalizada a mayusculas.
- Tipo de metodo controlado: `card`, `bank_account`, `clabe`, `other`.
- Tarjeta con longitud valida y algoritmo de Luhn.
- CLABE con exactamente 18 digitos.
- Cuenta bancaria con longitud alfanumerica controlada.
- Duplicados bloqueados por HMAC y restriccion unica.

## Manejo de errores

Use codigos HTTP claros:

- `401 Unauthorized`: usuario incorrecto, contrasena incorrecta o token invalido.
- `404 Not Found`: recurso inexistente o no perteneciente al usuario.
- `409 Conflict`: email o metodo de pago duplicado.
- `422 Unprocessable Entity`: errores de validacion.

En el login muestro mensajes separados para mejorar la experiencia local de la prueba: `Usuario incorrecto` cuando el correo no existe y `Contrasena incorrecta` cuando el usuario existe pero el password no coincide. En un ambiente productivo evaluaria usar un mensaje generico para reducir enumeracion de usuarios.

En el frontend muestro los mensajes de error en banners visibles para que el usuario entienda que ocurrio.

## Trazabilidad

La trazabilidad se guarda en `audit_logs` usando el servicio:

```text
backend/app/services/audit.py
```

Eventos registrados:

- Registro de usuario.
- Login exitoso.
- Login fallido.
- Logout.
- Creacion de metodo de pago.
- Intento duplicado bloqueado.
- Listado de metodos.
- Consulta de detalle.
- Desactivacion de metodo.

Tambien agregue el endpoint:

```text
GET /api/audit-logs/me
```

Con esto la actividad reciente se puede ver desde el frontend, no solo en base de datos.

## Deteccion de tarjetas de Mexico y Estados Unidos

Agregue una mejora relacionada con el contexto de wallet: deteccion de red, pais y banco emisor usando los primeros digitos de la tarjeta.

Endpoint:

```text
POST /api/payment-methods/detect-card
```

Servicio:

```text
backend/app/services/card_detection.py
```

La deteccion funciona con un catalogo local de BIN/IIN. Esto evita depender de un servicio externo durante la evaluacion y permite probar el flujo sin internet.

La red se puede inferir por rangos conocidos:

- Visa normalmente empieza con `4`.
- Mastercard usa rangos como `51-55` y `2221-2720`.
- American Express usa `34` o `37`.
- Discover usa rangos como `6011`, `65` y algunos `644-649`.

El pais o banco no se puede saber solo por decir "Visa". Para distinguir una Visa de Estados Unidos y una Visa de Mexico se necesita un BIN/IIN registrado en un catalogo. Por eso implemente un catalogo local extensible con ejemplos de emisores de Mexico y Estados Unidos. Si el BIN existe en el catalogo, el frontend muestra la institucion detectada y puede autocompletar el campo.

## Frontend

El frontend cubre las pantallas pedidas:

- Registro.
- Login.
- Vista principal/perfil.
- Listado de metodos de pago.
- Alta de metodo de pago.
- Detalle de metodo de pago.
- Desactivacion.
- Filtros y paginacion.
- Centro de seguridad.
- Actividad reciente.
- Deteccion de banco y red.

La interfaz esta organizada con:

- Resumen superior del usuario y estado de la wallet.
- Listado principal de metodos de pago.
- Filtros por tabs para activos, inactivos y todos.
- Selector por tipo de metodo.
- Modulo lateral con tabs: `Alta`, `Detalle`, `Seguridad`, `Actividad`.

Tome esta decision para que la experiencia se sintiera mas cercana a una app financiera y para evitar acciones duplicadas en la pantalla.

## Endpoints principales

### Autenticacion

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`

### Usuario

- `GET /api/users/me`

### Metodos de pago

- `GET /api/payment-methods`
- `POST /api/payment-methods`
- `GET /api/payment-methods/{id}`
- `DELETE /api/payment-methods/{id}`
- `POST /api/payment-methods/detect-card`

### Auditoria y seguridad

- `GET /api/audit-logs/me`
- `GET /api/security/me`

### Salud

- `GET /health`

## Configuracion por ambiente

Primero copia el archivo de variables de ambiente:

```bash
cp .env.example .env
```

Variables principales:

```text
DATABASE_URL=sqlite:///./wallet.db
JWT_SECRET_KEY=change-this-jwt-secret
ACCESS_TOKEN_EXPIRE_MINUTES=60
ENCRYPTION_KEY=...
FINGERPRINT_SECRET=change-this-fingerprint-secret
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Para una ejecucion local se puede usar como viene. Para un ambiente real cambiaria obligatoriamente:

- `JWT_SECRET_KEY`
- `ENCRYPTION_KEY`
- `FINGERPRINT_SECRET`

Para generar una nueva llave Fernet:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

El backend puede leer variables desde `.env` en la raiz o desde `backend/.env`.

El frontend usa `http://localhost:8000` por defecto. Si se quiere cambiar la URL de la API:

```bash
cd frontend
cp .env.example .env
```

Y ajustar:

```text
VITE_API_URL=http://localhost:8000
```

## Como levantar el backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verificar:

```bash
curl http://localhost:8000/health
```

Respuesta esperada:

```json
{"status":"ok"}
```

## Como levantar el frontend

```bash
cd frontend
npm install
npm run dev
```

Abrir:

```text
http://localhost:5173
```

## Base de datos

Por defecto use SQLite. La base local se crea en:

```text
backend/wallet.db
```

La informacion es persistente mientras se conserve ese archivo. Si se registra un usuario o metodo de pago y se reinicia el backend, los datos siguen disponibles porque quedan guardados en `backend/wallet.db`.

Cuando un metodo de pago se desactiva, no se borra fisicamente de la base. Se conserva el registro con:

```text
status = inactive
deactivated_at = fecha de desactivacion
```

Esto permite mantener historico y trazabilidad.

La aplicacion crea las tablas al arrancar. Tambien deje un script SQL de referencia:

```text
backend/scripts/schema.sql
```

El script incluye:

- Tabla `users`.
- Tabla `payment_methods`.
- Tabla `audit_logs`.
- Restriccion unica para duplicados.
- Indices para consultas frecuentes por usuario, estatus, tipo y fecha.

## Pruebas automatizadas

Para ejecutar las pruebas:

```bash
cd backend
pytest
```

Resultado verificado:

```text
5 passed
```

Las pruebas cubren:

- Registro.
- Login.
- Perfil autenticado.
- Alta de metodo de pago.
- Enmascarado del identificador.
- Prevencion de duplicados.
- Listado.
- Consulta de detalle.
- Desactivacion.
- Bloqueo de acceso a metodos de otro usuario.
- Consulta de auditoria del usuario.
- Validaciones especificas por tipo de metodo.
- Resumen de seguridad del usuario.
- Deteccion de metadata de tarjeta por BIN/IIN.

## Flujo manual recomendado

1. Abrir `http://localhost:5173`.
2. Registrar un usuario.
3. Revisar que entra al dashboard.
4. Capturar una tarjeta.
5. Usar `Detectar banco y red`.
6. Guardar el metodo.
7. Revisar que aparece en el listado con identificador enmascarado.
8. Intentar registrar el mismo metodo otra vez.
9. Confirmar que aparece error de duplicado.
10. Abrir el detalle del metodo.
11. Revisar el centro de seguridad.
12. Revisar la actividad reciente.
13. Desactivar el metodo.
14. Filtrar por activos, inactivos y todos.
15. Cerrar sesion.

## Cumplimiento contra la prueba tecnica

### Tecnologias requeridas

| Requisito | Como lo cumpli |
| --- | --- |
| Backend en Python | Todo el backend esta en `backend/app/`. |
| Frontend en JavaScript | Todo el frontend esta en `frontend/src/`. |
| Base de datos SQL | Use SQLite con SQLAlchemy y deje `backend/scripts/schema.sql`. |
| Documentacion clara | Este README explica instalacion, arquitectura, seguridad, endpoints, pruebas y evidencia. |
| Pruebas automatizadas | Inclui pytest en `backend/tests/test_auth_payments.py`. |
| Facilidad para levantar el proyecto | Hay pasos separados para backend y frontend. |

### Funcionalidades requeridas

| Requisito | Estado | Donde esta implementado |
| --- | --- | --- |
| Registro de usuario | Cumplido | `POST /api/auth/register` |
| Inicio de sesion | Cumplido | `POST /api/auth/login` |
| Cierre de sesion | Cumplido | `POST /api/auth/logout` |
| Consulta del perfil autenticado | Cumplido | `GET /api/users/me` |
| Registro de metodos de pago | Cumplido | `POST /api/payment-methods` |
| Listado del usuario autenticado | Cumplido | `GET /api/payment-methods` |
| Detalle de metodo de pago | Cumplido | `GET /api/payment-methods/{id}` |
| Eliminacion o desactivacion | Cumplido | `DELETE /api/payment-methods/{id}` con soft delete |
| Prevencion de duplicados | Cumplido | HMAC + restriccion unica |
| Trazabilidad | Cumplido | Tabla `audit_logs` y panel de actividad |

### Datos del metodo de pago

| Campo requerido | Como lo maneje |
| --- | --- |
| Tipo de metodo | `method_type`: tarjeta, cuenta bancaria, CLABE u otro. |
| Alias | Campo `alias`, validado. |
| Institucion | Campo `institution`, validado y autocompletable en tarjetas detectadas. |
| Moneda | Campo `currency`, normalizado a mayusculas. |
| Identificador | Se cifra, se genera HMAC y no se devuelve completo. |
| Estatus | `active` o `inactive`. |

### Pantallas del frontend

| Pantalla requerida | Estado |
| --- | --- |
| Registro | Cumplido |
| Login | Cumplido |
| Perfil o vista principal | Cumplido |
| Listado de metodos | Cumplido |
| Alta de metodo de pago | Cumplido |
| Detalle de metodo de pago | Cumplido |
| Eliminacion o desactivacion | Cumplido |
| Manejo de errores | Cumplido con banners visibles |

### Entregables

| Entregable | Estado |
| --- | --- |
| Repositorio con backend y frontend | Cumplido con carpetas `backend/` y `frontend/`. |
| Instrucciones para levantar el proyecto | Cumplido en este README. |
| Migraciones o script de base de datos | Cumplido con `backend/scripts/schema.sql`. |
| Archivo `.env.example` | Cumplido con `.env.example` y `frontend/.env.example`. |
| README con explicacion general | Cumplido con este documento. |

### Puntos adicionales cubiertos

| Punto adicional | Estado |
| --- | --- |
| Pruebas automatizadas | Cumplido con pytest. |
| Paginacion o filtros | Cumplido con `skip`, `limit`, `status` y `method_type`. |
| Soft delete | Cumplido con `status=inactive` y `deactivated_at`. |
| Separacion clara por capas | Cumplido con `api`, `models`, `schemas`, `services`, `core`. |
| Diagrama simple de arquitectura | Cumplido en este README. |
| Documentacion mas detallada | Cumplido en este README. |
| Configuracion por ambiente | Cumplido con `.env.example`. |
| Innovacion funcional | Deteccion de red, pais y banco por BIN/IIN. |
| Trazabilidad visible | Panel de actividad reciente. |
| Centro de seguridad | Resumen con activos, inactivos, duplicados bloqueados y ultimo login. |

## Screenshots

Inclui capturas reales del flujo principal para que la revision tenga evidencia visual del frontend y de las funciones clave.

| Pantalla | Evidencia |
| --- | --- |
| Login | ![Login](docs/screenshots/01-login.png) |
| Registro | ![Registro](docs/screenshots/02-registro.png) |
| Dashboard | ![Dashboard](docs/screenshots/03-dashboard.png) |
| Deteccion de tarjeta | ![Deteccion de tarjeta](docs/screenshots/04-deteccion-tarjeta.png) |
| Deteccion de tarjeta Mexico/Banorte | ![Deteccion Mexico](docs/screenshots/frontend-mx-deteccion.png) |
| Listado de metodos | ![Listado de metodos](docs/screenshots/05-listado-metodos.png) |
| Detalle, seguridad y actividad | ![Detalle y seguridad](docs/screenshots/06-detalle-y-seguridad.png) |
| Verificacion end to end del frontend | ![Verificacion frontend](docs/screenshots/frontend-e2e-verificacion.png) |

### Evidencia detallada por proceso

| Proceso | Screenshot |
| --- | --- |
| Login inicial | ![Login inicial](docs/screenshots/detailed/01-login-inicial.png) |
| Registro vacio | ![Registro vacio](docs/screenshots/detailed/02-registro-vacio.png) |
| Registro llenado | ![Registro llenado](docs/screenshots/detailed/03-registro-llenado.png) |
| Dashboard sin metodos | ![Dashboard sin metodos](docs/screenshots/detailed/04-dashboard-sin-metodos.png) |
| Alta de tarjeta llenada | ![Alta de tarjeta](docs/screenshots/detailed/05-alta-tarjeta-llenada.png) |
| Deteccion de banco y red | ![Deteccion banco red](docs/screenshots/detailed/06-deteccion-banco-red.png) |
| Metodo guardado y listado | ![Metodo guardado](docs/screenshots/detailed/07-metodo-guardado-listado.png) |
| Duplicado bloqueado | ![Duplicado bloqueado](docs/screenshots/detailed/08-duplicado-bloqueado.png) |
| Detalle del metodo | ![Detalle metodo](docs/screenshots/detailed/09-detalle-metodo.png) |
| Soft delete en activos | ![Soft delete](docs/screenshots/detailed/10-soft-delete-activos-vacio.png) |
| Filtro de inactivos | ![Filtro inactivos](docs/screenshots/detailed/11-filtro-inactivos.png) |
| Seguridad y trazabilidad final | ![Seguridad trazabilidad](docs/screenshots/detailed/12-seguridad-trazabilidad-final.png) |
| Actividad reciente | ![Actividad reciente](docs/screenshots/detailed/13-actividad-reciente.png) |

### Evidencia por criterio de evaluacion

| Criterio | Evidencia |
| --- | --- |
| Cumplimiento funcional | Alta, listado, detalle, desactivacion y logout desde frontend. |
| Seguridad y privacidad | Identificador cifrado en backend y enmascarado en frontend. |
| Calidad de arquitectura | Separacion por `api`, `models`, `schemas`, `services`, `core`. |
| Calidad de codigo | Responsabilidades separadas y cliente HTTP centralizado. |
| Diseno de base de datos | `schema.sql` con tablas, indices y restriccion unica. |
| Validaciones | Pydantic, Luhn, CLABE, cuenta bancaria y duplicados. |
| Manejo de errores | Banners de error y codigos HTTP adecuados. |
| Trazabilidad | `audit_logs` y panel de actividad reciente. |
| Frontend funcional | React con flujo completo de wallet. |
| Documentacion | README con instalacion, arquitectura, endpoints, pruebas y screenshots. |
| Pruebas | pytest con flujos principales. |

## Decisiones tecnicas

- Use SQLite para reducir friccion en la evaluacion local.
- Use JWT porque es suficiente para el alcance de la prueba.
- Use bcrypt para no guardar passwords en claro.
- Use Fernet para cifrar identificadores sensibles.
- Use HMAC para detectar duplicados sin exponer el identificador real.
- Use soft delete para conservar historico.
- Use auditoria para dejar trazabilidad.
- Agregue una consulta de auditoria para mostrar actividad reciente.
- Agregue validaciones especificas para tarjeta, CLABE y cuentas bancarias.
- Agregue un centro de seguridad con metodos activos, inactivos, duplicados bloqueados y ultimo login.
- Agregue deteccion local de red, pais y banco emisor por BIN/IIN para tarjetas incluidas en el catalogo.
- Organice el frontend con un modulo lateral de tabs para que la experiencia sea mas clara.

## Limitaciones conscientes

No implemente pagos reales, saldos, transferencias, recuperacion de password, 2FA, roles avanzados ni despliegue en la nube porque estan fuera del alcance de la prueba.

Para produccion agregaria:

- PostgreSQL.
- Migraciones con Alembic.
- Cookies `HttpOnly` o refresh tokens.
- Rate limiting en login.
- Rotacion de llaves.
- Logging estructurado.
- Pipeline de CI para ejecutar pruebas y build.
