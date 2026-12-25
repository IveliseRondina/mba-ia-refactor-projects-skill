# Project Analysis Heuristics (Phase 1)

Use these heuristics to inspect any backend codebase in a technology-agnostic way before running the audit.

---

## 1. File Discovery & Filtering

When scanning a project directory, **exclude** non-source and generated directories:
- Version control & tool folders: `.git/`, `.agents/`, `.claude/`, `.gemini/`, `.codex/`, `.vscode/`, `.idea/`
- Dependencies & environments: `node_modules/`, `venv/`, `.venv/`, `env/`, `__pycache__/`, `.pytest_cache/`, `vendor/`, `target/`, `bin/`, `obj/`
- Build outputs & databases: `dist/`, `build/`, `*.db`, `*.sqlite`, `*.sqlite3`, `*.pyc`, `package-lock.json`, `yarn.lock`, `poetry.lock`

Count only actual application source files (`.py`, `.js`, `.ts`, `.java`, `.go`, `.rb`, `.php`, `.cs`, etc.) when reporting `Source files: N files analyzed`.

---

## 2. Language & Framework Detection Matrix

| Manifest / Marker Files | Language | Common Frameworks to Check Inside Manifest/Imports |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `*.py` | Python | Flask, FastAPI, Django, Tornado, Bottle |
| `package.json`, `tsconfig.json`, `*.js`, `*.ts` | JavaScript / TypeScript (Node.js) | Express, Fastify, NestJS, Koa, Hapi |
| `pom.xml`, `build.gradle`, `*.java` | Java | Spring Boot, Quarkus, Micronaut |
| `go.mod`, `*.go` | Go | Gin, Echo, Fiber, net/http |
| `Gemfile`, `*.rb` | Ruby | Ruby on Rails, Sinatra |
| `composer.json`, `*.php` | PHP | Laravel, Symfony, Slim |
| `*.csproj`, `*.cs` | C# (.NET) | ASP.NET Core |

Always extract the **exact version** of the framework when declared in the manifest (e.g., `Flask 3.1.1`, `Express ^4.18.2`, `Flask 3.0.0 + Flask-SQLAlchemy 3.1.1`).

---

## 3. Database & Persistence Detection

Inspect imports, connection strings, and schema definitions:
- **Raw Drivers:** `sqlite3`, `psycopg2`, `pymysql`, `mysql2`, `pg`, `mongodb`, `better-sqlite3`
- **ORMs / Query Builders:** `flask_sqlalchemy`, `sqlalchemy`, `django.db`, `sequelize`, `typeorm`, `prisma`, `mongoose`, `knex`
- **Tables / Collections:** Extract table names from `CREATE TABLE`, ORM `__tablename__`, model class definitions, or migration files.
- **Storage mode:** Note whether the database is in-memory (`:memory:`), file-based (`sqlite:///...`), or external server.

---

## 4. Architecture Classification Heuristics

Classify the current architecture into one of these levels so Phase 3 can adapt appropriately:

1. **Monolithic / Unstructured:**
   - Few files (1–5) at the root or inside a single `src/` folder.
   - Routing, validation, business logic, SQL queries, and config mixed together.
   - Example: single `AppManager.js` class or flat `app.py` + `controllers.py` + `models.py` with all domains combined.
2. **Partially Layered / Pseudo-MVC:**
   - Folders like `models/`, `routes/`, `services/`, `utils/` already exist.
   - However, layers violate responsibilities (e.g., Fat Routes with business logic and DB queries, missing Controller layer, missing Config module, missing centralized error handling, mixed domain routes).
3. **Layered with Targeted Violations:**
   - Proper MVC/layered folders exist, with isolated anti-patterns (security flaws, N+1 queries, deprecated APIs, code duplication).

---

## 5. Endpoint & Domain Mapping

Before finishing Phase 1, build an internal inventory of:
- **Domain:** Business purpose and core entities (e.g., E-commerce API: products, users, orders; LMS API: users, courses, enrollments, payments; Task Manager API: tasks, users, categories, reports).
- **Endpoints:** Every route (`METHOD /path`), its input parameters/body, and its response shape. This inventory is the contract that Phase 3 MUST preserve.
