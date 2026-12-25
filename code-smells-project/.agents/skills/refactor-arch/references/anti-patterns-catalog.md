# Anti-Patterns & Code Smells Catalog (Phase 2)

Use this catalog to audit any backend codebase. Every finding MUST cite exact `file:line` references and follow the severity scale below.

## Severity Scale

- **CRITICAL:** Severe security vulnerabilities (SQL Injection, hardcoded credentials/secrets, broken cryptography, unauthenticated destructive/arbitrary-query endpoints, sensitive data leaks) or extreme architectural collapse (God Class / God Module mixing DB, business logic, and routing).
- **HIGH:** Strong MVC or SOLID violations (fat routes/controllers, tight coupling without DI, global mutable state, callback hell / missing transactions, deprecated APIs with upgrade/security impact, lack of centralized error handling).
- **MEDIUM:** Standardization, duplication, or moderate performance issues (N+1 queries, code duplication, missing/inconsistent input validation, bare exception swallowing, improper middleware usage).
- **LOW:** Readability and maintainability improvements (magic numbers/strings, poor variable naming, unused imports/dead code, `print()`/`console.log()` instead of structured logging, non-idiomatic constructs).

---

## Catalog (12 Anti-Patterns)

### 1. [CRITICAL] SQL Injection
- **Description:** Dynamic SQL statements built via string concatenation or interpolation with untrusted input.
- **Detection Signals:**
  - Python: `cursor.execute("SELECT ... " + var)`, `f"SELECT ... {var}"`, `"..." % var`
  - Node.js: ``db.run(`SELECT ... ${req.params.id}`)``, `"SELECT ... " + id`
  - Any language: SQL keywords (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) combined with `+` or template interpolation instead of `?`, `%s`, or `$1` placeholders.
- **Impact:** Arbitrary data exfiltration, modification, or deletion by attackers.

### 2. [CRITICAL] Hardcoded Credentials & Sensitive Data Exposure
- **Description:** Secrets, API keys, database passwords, SMTP credentials, or `SECRET_KEY` hardcoded in source code; or sensitive fields (passwords, hashes, secrets, credit card numbers) returned in HTTP responses or printed to logs.
- **Detection Signals:**
  - Literal assignments like `SECRET_KEY = "..."`, `password = "..."`, `paymentGatewayKey: "pk_live_..."`, `dbPass: "..."` without reading from environment variables.
  - Serializers (`to_dict()`, JSON responses) returning `password` / `senha` / `secret_key` fields.
  - Logging credit card numbers (`cc`), passwords, or API keys to stdout.
- **Impact:** Credential compromise, unauthorized access, compliance violations (PCI-DSS, LGPD/GDPR).

### 3. [CRITICAL] Weak or Broken Cryptography & Insecure Auth
- **Description:** Storing passwords in plaintext, using broken hashes (MD5, SHA-1, custom Base64 loops), or issuing predictable/fake authentication tokens.
- **Detection Signals:**
  - Plaintext password comparison (`WHERE email = ? AND senha = ?`).
  - `hashlib.md5(...)`, `hashlib.sha1(...)`, `crypto.createHash('md5')`, or custom encoding loops (`Buffer.from(...).toString('base64')`).
  - Predictable tokens like `'fake-jwt-token-' + str(user.id)`.
- **Impact:** Trivial password cracking via rainbow tables/brute force and account takeover.

### 4. [CRITICAL] God Class / God Module
- **Description:** A single class or file concentrates multiple domains and architectural layers (DB schema, queries, routing, validation, business logic, notifications).
- **Detection Signals:**
  - Single class/file > 150–200 lines handling 3+ distinct domain entities or 3+ architectural responsibilities.
  - Class named `*Manager`, `*Handler`, `*Helper`, or monolithic `models.py`/`controllers.py` covering all domains.
  - Unauthenticated destructive or raw-SQL admin endpoints embedded in the main app file (`/admin/query`, `/admin/reset-db`).
- **Impact:** High coupling, impossible to unit test in isolation, high regression risk on any change.

### 5. [HIGH] Fat Routes / Layer Responsibility Violation (MVC & SOLID)
- **Description:** HTTP route handlers execute database queries, business rules, aggregations, or side effects directly, or Models contain HTTP concerns/business orchestration.
- **Detection Signals:**
  - Route/Blueprint files directly importing `db.session`, executing ORM/SQL queries, validating business rules, and formatting complex reports.
  - Unrelated domain endpoints grouped in the same route file (e.g., `/categories` CRUD inside `report_routes.py`).
  - Controllers or entry points executing raw SQL (`health_check` running SQL directly).
- **Impact:** Violates Single Responsibility Principle and MVC separation; business logic cannot be reused or tested without HTTP context.

### 6. [HIGH] Global Mutable State & Tight Coupling (No DI)
- **Description:** Module-level mutable globals (shared DB connections, caches, counters) or classes instantiating their own infrastructure dependencies directly.
- **Detection Signals:**
  - Python: `global db_connection`, `check_same_thread=False` on a shared SQLite connection.
  - Node.js: `let globalCache = {}`, `let totalRevenue = 0`, `this.db = new sqlite3.Database(...)` hardcoded inside a business/route class constructor.
- **Impact:** Thread-safety bugs, race conditions, hidden side effects, and inability to inject mocks in tests.

### 7. [HIGH] Deprecated API Usage
- **Description:** Usage of obsolete language, standard library, framework, or ORM APIs scheduled for removal or known to have bugs/security flaws.
- **Detection Signals:**
  - **Python 3.12+:** `datetime.utcnow()`, `datetime.utcfromtimestamp()` → replace with `datetime.now(timezone.utc)`.
  - **SQLAlchemy 2.0 / Flask-SQLAlchemy 3.x:** `Model.query.get(id)` (Legacy `Query.get()`) → replace with `db.session.get(Model, id)`.
  - **Flask 2.x/3.x:** `@app.before_first_request`, `flask.Markup` (use `markupsafe.Markup`), `app.json_encoder`.
  - **Node.js:** `new Buffer(...)` (use `Buffer.from()`/`Buffer.alloc()`), `url.parse()` (use `new URL()`), `crypto.createCipher()` (use `createCipheriv()`), `fs.exists()`.
  - **Express:** `res.send(status, body)` (use `res.status(status).send(body)`), `app.del()` (use `app.delete()`).
- **Impact:** Deprecation warnings today, hard runtime crashes on minor/major runtime or dependency upgrades.

### 8. [HIGH] Missing Centralized Error Handling & Transaction Safety
- **Description:** Repetitive `try/except` blocks in every handler leaking raw exception strings, inconsistent error payloads, callback hell without error propagation, or multi-step DB writes without transactions.
- **Detection Signals:**
  - Every route/controller wraps its body in `try/except Exception as e: return jsonify({"erro": str(e)}), 500`.
  - Bare `except:` blocks swallowing errors silently.
  - Deeply nested callbacks (4+ levels) in Node.js with ignored `err` parameters.
  - Multi-table writes (e.g., create order + items + decrement stock; create user + enrollment + payment) or parent deletion without atomic transactions or cascade cleanup.
- **Impact:** Inconsistent API contracts, internal detail leakage, orphaned/corrupted database records.

### 9. [MEDIUM] N+1 Query Problem & Redundant Queries
- **Description:** Executing database queries inside a loop over fetched records, or running multiple separate `COUNT`/`SELECT` queries that could be combined.
- **Detection Signals:**
  - `for row in rows: cursor.execute(...)` or `for t in tasks: User.query.get(t.user_id)`.
  - `items.forEach(item => db.all/db.get(...))` (nested loops executing SQL).
  - Lazy-loaded relationships accessed inside serialization loops (`len(u.tasks)` for each user).
  - 5+ consecutive `COUNT(*)` queries on the same table that could be a single `GROUP BY` or `CASE WHEN` query.
- **Impact:** Linear or quadratic growth in database round-trips as data grows, causing severe latency.

### 10. [MEDIUM] Code Duplication & Missing Input Validation
- **Description:** Identical business logic, validation rules, or query hydration copy-pasted across multiple functions; or endpoints accepting unvalidated payloads/types.
- **Detection Signals:**
  - Repeated overdue-date calculation, order-item hydration, or field validation across 2+ handlers (even when a helper or model method already exists).
  - Unvalidated query params cast directly (`int(priority)`, `float(preco_min)`) causing 500 errors on bad input.
  - Missing validation for email format, numeric bounds, required fields, or entity existence before `DELETE`/`PUT`.
- **Impact:** Bug fixes must be applied in multiple places; malformed requests trigger unhandled 500 errors.

### 11. [LOW] Magic Numbers, Hardcoded Strings & Debug Config
- **Description:** Unexplained numeric thresholds, status lists, or debug flags scattered inline across code.
- **Detection Signals:**
  - Inline thresholds like `if faturamento > 10000: desconto = faturamento * 0.1`, `cc.startsWith("4")`, `len(title) < 3`, `priority <= 2`, `for (let i = 0; i < 10000; i++)`.
  - `debug=True` or `port=3000`/`5000` hardcoded directly in `app.run()` / `app.listen()`.
- **Impact:** Business rules are hard to understand, audit, and change safely.

### 12. [LOW] Poor Naming, Dead Code & Unstructured Logging
- **Description:** Cryptic single-letter variables, unused imports/helpers, non-idiomatic comparisons, or `print()`/`console.log()` used for application logging.
- **Detection Signals:**
  - Variables like `u`, `e`, `p`, `cid`, `cc`, `c`, `d`, `t`, `self = this`.
  - Unused imports (`os`, `sys`, `json`, `time`, `math`, `hashlib`, unused `totalRevenue`) or unused helper modules.
  - Non-idiomatic patterns (`type(x) == list` instead of `isinstance(x, list)`, `if cond: return True else: return False`).
  - `print("ERRO: " + str(e))` instead of Python `logging` or structured logger in Node.js.
- **Impact:** Reduced readability, higher cognitive load, noisy stdout in production.
