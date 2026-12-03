# Gimnasio Hybrid API (FastAPI + PostgreSQL SECURITY DEFINER + MongoDB)

API REST en Python diseñada para operar con **cero SQL directo sobre tablas**:

- **PostgreSQL (`usuario1`)**: el código solo invoca `CALL public.sp_*` y `SELECT public.fn_*`
  mediante una lista blanca explícita (`app/db/postgres.py`).
- **MongoDB (`gimnasio`)**: colecciones `ejercicios`, `rutinas` y `asistencias`, respetando los
  validadores `$jsonSchema` y el índice único parcial `idx_asistencia_abierta`, con validación
  cruzada hacia PostgreSQL.

## Estructura

```
python_api/
├── app/
│   ├── main.py            # crea la app, CORS, ciclo de vida de las conexiones
│   ├── core/              # config (.env), seguridad (JWT, bcrypt, roles), respuestas
│   ├── db/                # PostgresGateway, MongoGateway y dependencias (PG, Mongo)
│   ├── schemas/           # modelos Pydantic de entrada, por dominio
│   ├── services/          # lógica que cruza PostgreSQL y MongoDB (rutinas, asistencias)
│   ├── api/
│   │   ├── docs.py        # portal visual /docs
│   │   ├── pagination.py  # skip/limit opcionales para listados de MongoDB
│   │   └── v1/            # un router por recurso (clientes, ventas, rutinas, ...)
│   └── static/docs.html
├── sql/
│   ├── complemento_api.sql    # login, catálogos y derecho a rutina
│   └── optimizacion_api.sql   # fn_empleado_activo y fn_membresia_activa
└── requirements.txt
```

## Puesta en marcha

1. Entorno virtual e instalación (Python 3.13):
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # En Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Variables de entorno:
   ```bash
   cp .env.example .env
   ```
   Completa `PG_PASSWORD`, `MONGO_URI`, `JWT_SECRET` y el origen de tu frontend en `CORS_ORIGINS`.
3. Base de datos (como administrador de PostgreSQL, una sola vez):
   - `sql/complemento_api.sql` (ya incluido en tu script principal de PostgreSQL).
   - **`sql/optimizacion_api.sql`**: obligatorio para esta versión de la API. Sin él, crear
     rutinas y registrar entradas responde `501` ("Verifica la migración SQL").
4. Iniciar la API (desde `python_api/`):
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
5. Portal visual: `http://localhost:8000/docs` · Esquema: `http://localhost:8000/openapi.json`

## Autenticación

| `REQUIRE_AUTH` | Comportamiento |
|---|---|
| `false` (por defecto) | Todo es accesible sin token. Útil en desarrollo y para crear el primer administrador. La API avisa en el log al arrancar. |
| `true` | Todos los endpoints, salvo `POST /api/v1/auth/login` y `GET /api/v1/health`, exigen `Authorization: Bearer <token>`. `POST /api/v1/auth/usuarios` exige rol `administrador`. `JWT_SECRET` (≥ 32 caracteres) es obligatorio. |

Para producción: `REQUIRE_AUTH=true`, `ENABLE_DOCS=false` y un `JWT_SECRET` fijo.

## Paginación (MongoDB)

`GET /ejercicios`, `/rutinas` y `/asistencias` aceptan `skip` y `limit` opcionales.
Sin ellos devuelven todos los documentos, como antes.
