# MVC Architecture Guidelines (Phase 3)

These guidelines define the target **Model-View-Controller (MVC)** architecture in a technology-agnostic way, along with idiomatic adaptations for Python/Flask and Node.js/Express.

---

## 1. Layer Responsibilities & Dependency Flow

```text
HTTP Request
   │
   ▼
[Views / Routes]         ──► Parses HTTP params/body, validates input, delegates to Controller, formats HTTP response
   │
   ▼
[Controllers]            ──► Orchestrates use cases, enforces domain/business rules, coordinates Models & Services
   │
   ▼
[Models]                 ──► Abstracts persistence, schemas, parameterized queries, entity serialization (no secrets!)
   │
   ▼
[Database / Storage]     ◄── Configured via [Config] module (env vars, no hardcoded secrets)

Cross-cutting:
- [Middlewares / Error Handler] ──► Centralizes domain/validation/HTTP exception handling and request logging
- [Services] (optional)         ──► External integrations (email, payment gateway, notifications) or complex cross-entity logic
- [Entry Point / Composition Root] ──► Wires config, database, middlewares, controllers, and routes; boots the server
```

### Strict Dependency Rules
1. **Views / Routes** MAY call **Controllers** and input validators. They MUST NOT execute SQL/ORM queries directly or embed complex business rules.
2. **Controllers** MAY call **Models** and **Services**, and raise typed application/domain exceptions (e.g., `NotFoundError`, `ValidationError`, `ConflictError`). They MUST NOT depend directly on raw SQL strings or HTTP framework globals where avoidable.
3. **Models** handle data access and entity representation. They MUST NOT return sensitive fields (passwords/hashes) in public serializers and MUST NOT depend on HTTP request/response objects.
4. **Config** is the single source of truth for environment variables, secrets, ports, DB URIs, and domain constants.
5. **Middlewares / Error Handler** catches application and unexpected errors in one place, logs them via a proper logger, and returns consistent JSON error responses without leaking stack traces.

---

## 2. Target Directory Structure by Stack

### Python / Flask (Monolith → MVC or Partially Layered → Clean MVC)
```text
project/
├── app.py                        # Composition root (create_app factory + entry point)
├── config/
│   ├── __init__.py
│   └── settings.py               # Env-driven config & domain constants
├── database.py                   # DB connection/session helper (context-managed or SQLAlchemy db)
├── models/
│   ├── __init__.py
│   └── <entity>_model.py         # One model module per domain entity
├── controllers/
│   ├── __init__.py
│   └── <domain>_controller.py    # Business logic & orchestration per domain
├── views/ (or routes/)
│   ├── __init__.py
│   └── <domain>_routes.py        # Thin Flask Blueprints delegating to controllers
├── services/                     # Optional: notifications, reporting, external integrations
├── middlewares/
│   ├── __init__.py
│   └── error_handler.py          # Custom AppError classes + Flask error handlers
└── requirements.txt
```

### Node.js / Express (Monolith → MVC)
```text
project/
├── src/
│   ├── app.js                    # Composition root (buildApp factory + server boot)
│   ├── config/
│   │   ├── settings.js           # Env-driven config & constants
│   │   └── database.js           # Promise-wrapped SQLite/DB helper + schema/seed + transactions
│   ├── models/
│   │   └── <Entity>Model.js      # Data access layer per entity (parameterized queries)
│   ├── controllers/
│   │   └── <Domain>Controller.js # Business logic & HTTP response orchestration
│   ├── views/ (or routes/)
│   │   └── <domain>Routes.js     # Thin Express Routers binding paths to controller methods
│   ├── services/
│   │   └── <Service>.js          # Password hashing, payment gateway, cache/audit services
│   └── middlewares/
│       └── errorHandler.js       # Custom AppError classes + Express (err, req, res, next) middleware
└── package.json
```

---

## 3. Adapting to Project Maturity

- **Unstructured Monolith:** Create the full MVC folder structure cleanly. Remove legacy monolithic files once all logic has been migrated and verified.
- **Partially Organized Project:** Keep existing working module names where helpful (e.g., `models/`, `routes/`, `services/`), add the missing MVC layers (`config/`, `controllers/`, `middlewares/`), split mixed-concern route files (e.g., separate `category_routes.py` from `report_routes.py`), and refactor models/routes to eliminate all audited smells without breaking existing scripts like `seed.py`.

---

## 4. Backward Compatibility & Security Balance

- Preserve all existing public endpoints, HTTP methods, request body keys, and response JSON shapes so existing clients (`api.http`, curl tests, frontends) keep working seamlessly.
- For dangerous debug/admin backdoors (such as arbitrary raw SQL execution `/admin/query` or unauthenticated DB wipe `/admin/reset-db`), remove or protect them behind an explicit admin/dev guard and document the security change clearly in the Phase 3 summary.
- Never expose `password`, `senha`, `secret_key`, or raw credit card numbers in responses or logs.
