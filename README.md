# ADSO-25T4-FacturApp_BackEnd

Backend (API REST) de **FacturApp para Postobón**: controla la **entrega de repuestos de refrigeración** a las **empresas contratistas** que reparan las neveras. La oficina registra una **remisión**, le agrega los repuestos, el sistema **descuenta el inventario** y calcula el total.

Hecho con **Python + Flask + SQLAlchemy + PyMySQL (MySQL) + PyJWT**, siguiendo la estructura enseñada en clase: **rutas** (reciben y validan) + **modelos** (hablan con la base de datos).

## Cómo ejecutarlo

```bash
py -m venv .venv
source .venv/Scripts/activate        # en Git Bash
pip install -r requirements.txt
cp .env.example .env                 # y poner los datos de MySQL y una JWT_SECRET_KEY
cd src
flask run --debug
```

La base de datos `facturapp_25t4` debe existir en MySQL. Las **tablas las crea el código** (Code First).

El **primer administrador** se registra con `POST /api/v1/register` y luego se le da el rol en la base de datos:
```sql
UPDATE users SET role = 'ADMIN' WHERE email = 'admin@postobon.com';
```

## Estructura

```
src/
├── app.py                      ← punto de inicio: Flask, rutas, create_all, cierre de sesión
├── models/                     ← SOLO hablan con la base de datos
│   ├── __init__.py             ← conexión: engine, session, Base (lee .env)
│   ├── users.py                ← usuarios y roles (ADMIN, SELLER, PENDING)
│   ├── categories.py           ← categorías de repuestos
│   ├── products.py             ← repuestos (precio y stock)
│   ├── clients.py              ← contratistas
│   ├── invoices.py             ← remisiones (entregas)
│   └── invoice_details.py      ← repuestos de cada remisión
├── routes/
│   ├── __init__.py             ← register_routes(app)
│   └── v1/                     ← rutas versionadas: /api/v1/...
└── utils/
    ├── auth.py                 ← token JWT, @token_required, @role_required
    └── responses.py            ← respuestas comunes (errores y paginación)
```

## Endpoints (`/api/v1`)

| Recurso | Endpoints | ADMIN | SELLER (oficina) |
|---|---|:---:|:---:|
| Auth | `POST /register`, `POST /login` | público | público |
| Usuarios | `GET /users`, `PUT /users/<id>/role` | ✅ | ❌ |
| Categorías | `GET /categories`, `GET /categories/<id>` | ✅ | ✅ |
|  | `POST /categories`, `PUT /categories/<id>` | ✅ | ❌ |
| Repuestos | `GET /products`, `GET /products/<id>` | ✅ | ✅ |
|  | `POST /products`, `PUT /products/<id>` | ✅ | ❌ |
| Contratistas | `GET /clients`, `GET /clients/<id>` | ✅ | ✅ |
|  | `POST /clients`, `PUT /clients/<id>` (desactivar con `"active": 0`) | ✅ | ❌ |
| Remisiones | `POST /invoices`, `GET /invoices`, `GET /invoices/<id>`, `GET /invoices/<id>/full` | ✅ | ✅ (solo a su nombre) |
|  | `PUT /invoices/<id>/complete` | ✅ | ✅ |
|  | `PUT /invoices/<id>`, `DELETE /invoices/<id>` (cancela y devuelve el stock) | ✅ | ❌ |
| Repuestos de la remisión | `POST /invoices/<id>/details`, `GET /invoices/<id>/details` | ✅ | ✅ |
|  | `PUT /invoices/<id>/details/<detail_id>`, `DELETE /invoices/<id>/details/<detail_id>` | ✅ | ❌ |

Códigos: **200** OK · **201** creado · **400** datos inválidos · **401** sin token · **403** sin permiso · **404** no existe · **409** remisión completada o cancelada.

## Postman

En `postman/` están la colección **Test FacturApp** y el ambiente **FacturApp Local** (`base_url`). Ejecuta **Login ADMIN** o **Login OFICINA**: el token se guarda solo en `{{token}}`.
