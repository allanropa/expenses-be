# Backend (FastAPI)

API REST de finanzas personales.

## Requisitos

- Python 3.12+
- PostgreSQL (opcional; SQLite funciona para desarrollo local)

## Desarrollo local (sin Docker)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

- API: `http://localhost:8000`
- OpenAPI: `http://localhost:8000/docs`

Para corregir únicamente la fecha de un movimiento existente, usa
`PATCH /api/transactions/{id}` con `{"transaction_date": "2026-03-03"}`.
Se actualiza también la fecha efectiva de su operación, sin cambiar importes,
el pago original ni otros movimientos asociados. Las compras de tarjeta no
admiten esta corrección porque su fecha determina cuotas y fechas de corte.

Con `DATABASE_URL=sqlite:///./expenses.db` no se necesita PostgreSQL.

## MCP

El endpoint MCP Streamable HTTP sin estado está disponible en `POST /mcp`.
Configura `MCP_API_TOKEN` con un secreto fijo y `MCP_USER_EMAIL` con el correo
del usuario activo cuyos datos se expondrán. El cliente debe enviar
`Authorization: Bearer <MCP_API_TOKEN>` en cada solicitud. Sin ambas variables
el acceso está deshabilitado. Usa un secreto largo y aleatorio, HTTPS fuera del
entorno local y cambia el token en la configuración para revocarlo. Este token
no sirve para la API REST. No se ofrece autenticación OAuth.

Las herramientas `list_categories`, `list_accounts` y `list_cards` devuelven
solo elementos activos del usuario autenticado. Las cuentas y tarjetas no
incluyen saldos, deuda, crédito disponible ni límites. El transporte devuelve
respuestas JSON y no admite conexiones SSE ni sesiones MCP persistentes.

`list_transactions` consulta movimientos activos del usuario configurado,
incluidos ingresos, gastos, pagos y transferencias. Permite filtrar con
`date_from`, `date_to` (fechas inclusivas), `transaction_type` (`income`,
`expense`, `payment` o `transfer`), `account_id`, `card_id` y `category_id`.
Los filtros se combinan; en transferencias, la cuenta puede ser origen o destino.
Devuelve datos financieros y notas, ordenados por creación descendente; `limit`
por defecto es 50 (máximo 100) y `offset` por defecto es 0. El token MCP permite
leer estos datos sensibles; protégelo como una credencial de lectura y escritura.

`create_transaction` registra ingresos o gastos en una cuenta activa del usuario,
con las mismas validaciones que la API REST. Requiere `transaction_type`
(`income` o `expense`), `amount`, `currency`, `transaction_date`, `account_id`,
`category_id` e `idempotency_key`. Usa una clave diferente para cada movimiento
y la misma clave con los mismos datos para reintentar sin duplicarlo. También
acepta categorías adicionales, descripción y notas. Para registrar una compra
con tarjeta, usa `transaction_type: "expense"`, `card_id` en lugar de
`account_id` y una `description` obligatoria; `installments_count` es opcional
y por defecto es 1. Las compras con tarjeta admiten una sola categoría. No crea
transferencias. **El token MCP permite crear movimientos**, además de
consultar datos; protégelo como una credencial de escritura.

## Pruebas

```bash
pytest
```

## Docker

Docker Compose requires `POSTGRES_PASSWORD` in `.env`; use a long random value.
The database is intentionally not published on the host network.

La imagen se construye desde `Dockerfile`. En el despliegue completo
(orquestado desde la raíz del repositorio) el servicio arranca con:

```bash
alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Las variables de entorno (`DATABASE_URL`, `COOKIE_SECURE`,
`FRONTEND_ORIGIN`, etc.) las inyecta `docker-compose.yml` en la raíz.

## Lista permitida de registros

`REGISTRATION_EMAIL_WHITELIST` acepta correos separados por comas y compara sin
distinguir mayúsculas de minúsculas. Los registros están bloqueados si la
variable está vacía. Para desarrollo, `*` permite cualquier correo; en
producción se recomienda configurar únicamente las direcciones autorizadas.
