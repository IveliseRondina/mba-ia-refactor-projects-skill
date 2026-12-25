# Refactoring Playbook (Phase 3)

Concrete before/after transformation patterns for the anti-patterns in `./anti-patterns-catalog.md`. Apply the pattern that matches the project's language and framework.

---

## Pattern 1: Parameterized Queries (Eliminate SQL Injection)

**Before (Python — vulnerable):**
```python
cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))
cursor.execute("INSERT INTO produtos (nome, preco) VALUES ('" + nome + "', " + str(preco) + ")")
```

**After (Python — parameterized):**
```python
cursor.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,))
cursor.execute("INSERT INTO produtos (nome, preco) VALUES (?, ?)", (nome, preco))
```

**Before (Node.js — vulnerable):**
```js
db.get(`SELECT * FROM users WHERE email = '${email}'`, cb);
```

**After (Node.js — parameterized):**
```js
const user = await db.get('SELECT id, name, email FROM users WHERE email = ?', [email]);
```

---

## Pattern 2: Externalize Configuration & Secrets

**Before:**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
```

**After (`config/settings.py`):**
```python
import os
import secrets

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    DATABASE_PATH = os.getenv("DATABASE_PATH", "loja.db")
    PORT = int(os.getenv("PORT", "5000"))
```

**After (Node.js `src/config/settings.js`):**
```js
module.exports = {
  port: Number(process.env.PORT) || 3000,
  dbPath: process.env.DB_PATH || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || 'test_gateway_key',
};
```

---

## Pattern 3: Replace Weak/Plaintext Passwords with Secure Hashing & Safe Serialization

**Before (Python — MD5 + password leak):**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()

def to_dict(self):
    return {'id': self.id, 'email': self.email, 'password': self.password}
```

**After (Python — Werkzeug PBKDF2/scrypt + safe serializer):**
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, pwd: str) -> None:
    self.password = generate_password_hash(pwd)

def check_password(self, pwd: str) -> bool:
    return check_password_hash(self.password, pwd)

def to_dict(self) -> dict:
    return {'id': self.id, 'name': self.name, 'email': self.email, 'role': self.role}
```

**After (Node.js — native `crypto.scrypt` with random salt):**
```js
const crypto = require('crypto');

function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = crypto.scryptSync(password, salt, 64).toString('hex');
  return `${salt}:${derived}`;
}
```

---

## Pattern 4: Decompose God Class / Fat Routes into MVC Layers

**Before (Monolith / Fat Route):**
```python
@task_bp.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    if not data or len(data.get('title', '')) < 3:
        return jsonify({'error': 'Título inválido'}), 400
    task = Task(title=data['title'])
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201
```

**After (Thin Route + Controller + Model):**
```python
# routes/task_routes.py (View/Route)
@task_bp.route('/tasks', methods=['POST'])
def create_task():
    payload = request.get_json(silent=True)
    result = task_controller.create_task(payload)
    return jsonify(result), 201

# controllers/task_controller.py (Controller)
def create_task(data: dict) -> dict:
    validated = validate_task_payload(data, partial=False)
    task = TaskModel.create(**validated)
    return task.to_dict()
```

---

## Pattern 5: Centralized Error Handling Middleware

**Before (Repeated try/except leaking internal errors):**
```python
def buscar_produto(id):
    try:
        produto = models.get_produto_por_id(id)
        if not produto:
            return jsonify({"erro": "Produto não encontrado"}), 404
        return jsonify({"dados": produto, "sucesso": True}), 200
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
```

**After (Python `middlewares/error_handler.py`):**
```python
class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"erro": err.message, "sucesso": False}), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        app.logger.exception("Unhandled exception")
        return jsonify({"erro": "Erro interno do servidor", "sucesso": False}), 500
```

**After (Node.js `src/middlewares/errorHandler.js`):**
```js
class AppError extends Error {
  constructor(message, statusCode = 400) {
    super(message);
    this.statusCode = statusCode;
  }
}

function errorHandler(err, req, res, next) {
  if (err instanceof AppError) {
    return res.status(err.statusCode).json({ error: err.message });
  }
  console.error('[ERROR]', err.message);
  return res.status(500).json({ error: 'Erro interno do servidor' });
}
```

---

## Pattern 6: Eliminate N+1 Queries with JOINs & Aggregations

**Before (N+1 queries in loop):**
```python
for row in pedidos:
    itens = cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = ?", (row["id"],)).fetchall()
    for item in itens:
        prod = cursor3.execute("SELECT nome FROM produtos WHERE id = ?", (item["produto_id"],)).fetchone()
```

**After (Single JOIN query + in-memory grouping):**
```python
cursor.execute("""
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           ip.produto_id, ip.quantidade, ip.preco_unitario,
           COALESCE(pr.nome, 'Desconhecido') AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = ip.produto_id
    ORDER BY p.id
""")
```

**After (SQLAlchemy Eager Loading + GROUP BY):**
```python
tasks = db.session.scalars(
    db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
).all()
```

---

## Pattern 7: Replace Deprecated APIs with Modern Equivalents

**Before (Python 3.12+ / SQLAlchemy 2.0 deprecated):**
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
user = User.query.get(user_id)
```

**After (Modern Python & SQLAlchemy 2.0):**
```python
from datetime import datetime, timezone

def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utc_now)
user = db.session.get(User, user_id)
```

---

## Pattern 8: Replace Callback Hell with Async/Await & Transactions

**Before (Node.js nested callbacks without transaction):**
```js
this.db.run("INSERT INTO enrollments ...", [userId, cid], function(err) {
  self.db.run("INSERT INTO payments ...", [this.lastID, ...], function(err) {
    self.db.run("INSERT INTO audit_logs ...", [...], (err) => { ... });
  });
});
```

**After (Promise wrapper + explicit SQLite transaction):**
```js
async function runInTransaction(db, fn) {
  await db.run('BEGIN TRANSACTION');
  try {
    const result = await fn();
    await db.run('COMMIT');
    return result;
  } catch (err) {
    await db.run('ROLLBACK');
    throw err;
  }
}
```

---

## Pattern 9: Extract Global Mutable State & Inject Dependencies

**Before (Global connection / hardcoded dependency):**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```

**After (Request-scoped DB connection via Flask `g` + teardown):**
```python
from flask import g, current_app
import sqlite3

def get_db():
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE_PATH"])
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db

def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
```

---

## Pattern 10: Replace Magic Numbers, Dead Code & Print Statements

**Before:**
```python
if faturamento > 10000:
    desconto = faturamento * 0.1
print("Produto criado com ID: " + str(id))
```

**After:**
```python
DISCOUNT_TIERS = (
    (10000.0, 0.10),
    (5000.0, 0.05),
    (1000.0, 0.02),
)
logger.info("Produto criado com ID: %s", produto_id)
```
