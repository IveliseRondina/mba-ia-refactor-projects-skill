================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1 / SQLite)
Files:   11 analyzed | ~1152 lines of code

## Summary
CRITICAL: 2 | HIGH: 3 | MEDIUM: 2 | LOW: 2

## Findings

### [CRITICAL] Weak Password Hashing (MD5) & Password Hash Exposure
- **File:** `models/user.py:21, 29-32`, `routes/user_routes.py:32, 83, 127, 209`
- **Description:** `User.set_password()` e `check_password()` utilizam `hashlib.md5()` (criptograficamente quebrado e sem salt). Além disso, `User.to_dict()` inclui `'password': self.password`, expondo o hash da senha em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`.
- **Impact:** Quebra trivial de senhas via rainbow tables/força bruta e exposição direta de credenciais em respostas da API.
- **Recommendation:** Substituir MD5 por `werkzeug.security.generate_password_hash` / `check_password_hash` e remover o campo `'password'` de `User.to_dict()`.

### [CRITICAL] Hardcoded Secrets, SMTP Credentials & Insecure Fake Auth Token
- **File:** `app.py:11-13`, `services/notification_service.py:7-10`, `routes/user_routes.py:210`
- **Description:** `SECRET_KEY = 'super-secret-key-123'` está hardcoded em `app.py`, credenciais SMTP (`email_user`, `email_password = 'senha123'`) estão hardcoded em `NotificationService`, e `POST /login` gera um token previsível (`'fake-jwt-token-' + str(user.id)`).
- **Impact:** Comprometimento da chave secreta, vazamento de credenciais de e-mail e falsificação trivial de tokens de autenticação.
- **Recommendation:** Extrair todas as configurações e segredos para `config/settings.py` via variáveis de ambiente e gerar tokens assinados com `itsdangerous.URLSafeTimedSerializer` (já incluído no Flask).

### [HIGH] Fat Routes, Missing Controller Layer & Mixed Domain Blueprints
- **File:** `routes/task_routes.py:1-299`, `routes/user_routes.py:1-211`, `routes/report_routes.py:1-223`
- **Description:** Apesar de possuir pastas `models/` e `routes/`, não existe camada `controllers/` nem `middlewares/`. Todas as rotas contêm regras de negócio, validações manuais, acesso direto ao `db.session` e agregações complexas. Além disso, `report_routes.py:157-223` mistura todo o CRUD de `/categories` dentro do blueprint de relatórios.
- **Impact:** Violação de MVC e SRP; lógica de negócio acoplada ao contexto HTTP e difícil de testar isoladamente.
- **Recommendation:** Introduzir `controllers/` (`task_controller.py`, `user_controller.py`, `category_controller.py`, `report_controller.py`), separar `routes/category_routes.py` de `routes/report_routes.py`, manter rotas enxutas e adicionar `middlewares/error_handler.py`.

### [HIGH] Deprecated API Usage (`datetime.utcnow()` and `Model.query.get()`)
- **File:** `models/task.py:15, 16, 52`, `models/user.py:14`, `models/category.py:11`, `routes/task_routes.py:31, 42, 51, 66, 71, 116, 121, 158, 189, 195, 215, 228, 285`, `routes/user_routes.py:28, 93, 134, 154, 173`, `routes/report_routes.py:33, 40, 43, 69, 103, 130, 192, 213`, `services/notification_service.py:34`, `utils/helpers.py:38`, `seed.py:66-75`
- **Description:** Uso disseminado de `datetime.utcnow()` (deprecated no Python 3.12+) e `Model.query.get(id)` (Legacy `Query.get()`, deprecated no SQLAlchemy 2.0 / Flask-SQLAlchemy 3.1+).
- **Impact:** Gera `DeprecationWarning` / `LegacyAPIWarning` hoje e causará quebras em atualizações futuras de Python e SQLAlchemy.
- **Recommendation:** Substituir `datetime.utcnow()` por helper `utc_now()` baseado em `datetime.now(timezone.utc)` e substituir `Model.query.get(id)` por `db.session.get(Model, id)`.

### [HIGH] Missing Centralized Error Handling & Bare `except:` Clauses
- **File:** `routes/task_routes.py:63, 136, 204, 236`, `routes/user_routes.py:129, 148`, `routes/report_routes.py:187, 207, 221`, `utils/helpers.py:45, 49, 89`
- **Description:** Não há tratamento centralizado de erros no Flask; diversos handlers utilizam `except:` genérico (bare except) que engole qualquer exceção (incluindo erros de sistema) sem logging adequado, além de `search_tasks` fazer `int(priority)`/`int(user_id)` sem validação (retornando 500).
- **Impact:** Falhas silenciosas, depuração difícil e respostas inconsistentes.
- **Recommendation:** Implementar `middlewares/error_handler.py` com exceções de domínio tipadas, remover todos os bare `except:` e validar parâmetros de busca retornando HTTP 400.

### [MEDIUM] N+1 Query Problems & Excessive Sequential Aggregations
- **File:** `routes/task_routes.py:41-56`, `routes/report_routes.py:15-68, 161-165`, `routes/user_routes.py:14-24`
- **Description:** `get_tasks()` executa 2 queries por task (`User.query.get` e `Category.query.get`) dentro do loop; `get_users()` dispara lazy-load de `u.tasks` por usuário; `get_categories()` faz `COUNT` por categoria em loop; `summary_report()` executa 12+ queries separadas e depois busca todas as tasks de cada usuário dentro de um loop.
- **Impact:** Crescimento linear de round-trips ao banco de dados e degradação de performance em listagens e relatórios.
- **Recommendation:** Utilizar `joinedload(Task.user, Task.category)` em `get_tasks()` e queries agregadas com `GROUP BY` / `LEFT JOIN` para usuários, categorias e relatórios.

### [MEDIUM] Extensive Code Duplication & Unused Validation Helpers
- **File:** `routes/task_routes.py:30-39, 70-79, 283-288`, `routes/user_routes.py:172-181`, `routes/report_routes.py:31-36, 129-132`, `utils/helpers.py:19-116`
- **Description:** A lógica de verificação de atraso (`due_date < now and status not in ('done', 'cancelled')`) está copiada em 6 lugares diferentes mesmo já existindo `Task.is_overdue()` no model. Validações de task e email estão duplicadas em múltiplas rotas enquanto `utils/helpers.py` define `validate_email`, `process_task_data` e constantes que nunca são chamadas.
- **Impact:** Código redundante, alto custo de manutenção e risco de regras divergentes.
- **Recommendation:** Reutilizar `Task.is_overdue()` em todos os pontos e centralizar validações e constantes compartilhadas.

### [LOW] Unused Imports & Dead Code
- **File:** `app.py:7`, `models/task.py:3`, `routes/task_routes.py:7`, `routes/user_routes.py:6`, `routes/report_routes.py:7-8`, `utils/helpers.py:3-7`
- **Description:** Múltiplos imports não utilizados (`os`, `sys`, `json`, `time`, `math`, `hashlib`, `format_date`, `calculate_percentage`) e funções não utilizadas em `utils/helpers.py`.
- **Impact:** Poluição visual, ruído em ferramentas de lint e confusão sobre dependências reais.
- **Recommendation:** Limpar todos os imports não utilizados e remover código morto.

### [LOW] Non-Idiomatic Python, Magic Numbers & Hardcoded Debug Mode
- **File:** `models/task.py:40-59`, `models/user.py:34-38`, `routes/task_routes.py:96, 100, 113, 141, 166, 182, 210`, `routes/report_routes.py:43, 127`, `app.py:34`
- **Description:** Uso de `type(tags) == list` em vez de `isinstance(tags, list)`, blocos verbosos `if cond: return True else: return False`, números mágicos (`3`, `200`, `1`, `5`, `7`, `4`), `print()` para logs e `debug=True` hardcoded em `app.run()`.
- **Impact:** Reduz legibilidade e contraria boas práticas idiomáticas de Python/Flask.
- **Recommendation:** Adotar Python idiomático, extrair constantes para `config/settings.py`, substituir `print()` por `logging` e ler `DEBUG`/`PORT` do ambiente.

================================
Total: 9 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
