# Refatoração Arquitetural Automatizada com Custom Skill (`refactor-arch`)

Projeto desenvolvido para o desafio do módulo **Desenvolvimento de Software e Aplicações com IA**, implementando a skill agnóstica de tecnologia `refactor-arch` (padrão **Antigravity** em `.agents/skills/refactor-arch/`) para analisar, auditar e refatorar projetos legados em Python/Flask e Node.js/Express para o padrão arquitetural **MVC (Model-View-Controller)**.

---

## Sumário

1. [Análise Manual](#análise-manual)
2. [Construção da Skill](#construção-da-skill)
3. [Resultados](#resultados)
4. [Como Executar](#como-executar)

---

## Análise Manual

Antes de projetar a skill, cada um dos 3 projetos legados foi inspecionado manualmente para mapear vulnerabilidades de segurança, violações de MVC/SOLID, gargalos de banco de dados, APIs deprecated e problemas de qualidade de código.

### Projeto 1 — `code-smells-project` (Python / Flask 3.1.1 — API de E-commerce)

| # | Severidade | Problema | Localização | Justificativa |
|---|---|---|---|---|
| 1 | **CRITICAL** | **SQL Injection generalizado** | `models.py:28, 46-49, 56-60, 66, 90, 108-110, 125-128, 275-293` | Quase todas as consultas concatenam strings diretamente com parâmetros da requisição, permitindo bypass de login e extração/destruição de dados. |
| 2 | **CRITICAL** | **Endpoints administrativos destrutivos sem autenticação** | `app.py:48-77` | `/admin/reset-db` apaga todo o banco e `/admin/query` executa SQL arbitrário enviado via JSON sem qualquer controle de acesso. |
| 3 | **CRITICAL** | **Credenciais hardcoded, senhas em texto puro e vazamento no `/health`** | `app.py:7`, `controllers.py:289`, `models.py:78, 97` | `SECRET_KEY` fica fixa no código e exposta na resposta de `/health`; senhas são salvas em plaintext e devolvidas nas listagens de usuários. |
| 4 | **HIGH** | **Conexão SQLite global mutável e falta de error handling centralizado** | `database.py:4-11`, `controllers.py:5-292` | Uma conexão global com `check_same_thread=False` gera risco de concorrência; cada controller repete `try/except` expondo `str(e)`. |
| 5 | **MEDIUM** | **Queries N+1 triplamente aninhadas** | `models.py:171-231` | `get_pedidos_usuario` e `get_todos_pedidos` disparam consultas separadas para itens e produtos dentro de loops aninhados (`N*M + N + 1` queries). |
| 6 | **MEDIUM** | **Duplicação de código e parâmetros de busca não validados** | `models.py:171-231`, `controllers.py:23-95, 111-127` | Hidratação de pedidos e validação de produtos estão copiadas em múltiplos lugares; `float(preco_min)` quebra com HTTP 500 em entradas inválidas. |
| 7 | **LOW** | **Magic numbers e listas hardcoded inline** | `models.py:252-258`, `controllers.py:46-52, 239` | Faixas de desconto (`10000`, `5000`, `0.1`), categorias e status estão soltos em vez de centralizados em configuração. |
| 8 | **LOW** | **Logging via `print()` com concatenação e `debug=True` fixo** | `controllers.py:8-247`, `app.py:8, 88` | Polui stdout sem níveis de severidade ou timestamps e força modo debug em produção. |

### Projeto 2 — `ecommerce-api-legacy` (Node.js / Express 4.18.2 — LMS API com Checkout)

| # | Severidade | Problema | Localização | Justificativa |
|---|---|---|---|---|
| 1 | **CRITICAL** | **God Class (`AppManager`)** | `src/AppManager.js:4-141` | Uma única classe concentra conexão SQLite, criação de tabelas, seed, rotas HTTP, validação, pagamento, matrícula, relatório financeiro e deleção de usuário. |
| 2 | **CRITICAL** | **Credenciais hardcoded e exposição de cartão de crédito em logs** | `src/utils.js:1-7`, `src/AppManager.js:45` | `dbPass` e `paymentGatewayKey` estão fixos no código; o número completo do cartão e a chave do gateway são impressos via `console.log`. |
| 3 | **CRITICAL** | **Criptografia quebrada (`badCrypto`) bloqueando o event loop** | `src/utils.js:17-23` | Loop síncrono de 10.000 iterações com Base64 truncado em 10 caracteres não oferece segurança criptográfica e trava a thread única do Node.js. |
| 4 | **HIGH** | **Callback hell, falta de transações e registros órfãos** | `src/AppManager.js:28-78, 130-137` | 6 níveis de callbacks sem transação atômica no checkout e `DELETE /api/users/:id` deixando matrículas e pagamentos órfãos sem checar `err`. |
| 5 | **MEDIUM** | **Queries N+1 triplamente aninhadas no relatório financeiro** | `src/AppManager.js:80-128` | Busca cursos, depois matrículas por curso, depois usuário e pagamento por matrícula, usando contadores manuais sujeitos a travamento em caso de erro. |
| 6 | **MEDIUM** | **Validação de entrada insuficiente e ausência de 404** | `src/AppManager.js:29-36, 130-137` | Falta validação de formato de email, tipo de `c_id` e verificação de existência de usuário antes de deletar. |
| 7 | **LOW** | **Nomenclatura críptica de variáveis** | `src/AppManager.js:26, 29-33, 52, 89, 102` | Identificadores como `u`, `e`, `p`, `cid`, `cc`, `c`, `enr`, `self = this` prejudicam a legibilidade e manutenção. |
| 8 | **LOW** | **Magic numbers/strings e porta hardcoded** | `src/AppManager.js:46, 68`, `src/utils.js:6, 19` | Prefixo `"4"`, senha padrão `"123456"`, `10000` iterações e porta `3000` fixos sem variáveis de ambiente. |

### Projeto 3 — `task-manager-api` (Python / Flask 3.0.0 + SQLAlchemy — API de Task Manager)

| # | Severidade | Problema | Localização | Justificativa |
|---|---|---|---|---|
| 1 | **CRITICAL** | **Hash MD5 inseguro e exposição do hash de senha na API** | `models/user.py:21, 29-32`, `routes/user_routes.py:32, 83, 127, 209` | MD5 sem salt é vulnerável a quebra imediata e `User.to_dict()` inclui `'password'` em respostas de endpoints de usuário e login. |
| 2 | **CRITICAL** | **Segredos/SMTP hardcoded e token de autenticação falso** | `app.py:13`, `services/notification_service.py:7-10`, `routes/user_routes.py:210` | `SECRET_KEY` e senha SMTP estão no código-fonte; `/login` retorna `'fake-jwt-token-' + str(user.id)` trivialmente falsificável. |
| 3 | **HIGH** | **Fat Routes, ausência de Controllers e APIs deprecated** | `routes/*.py`, `models/*.py`, `seed.py` | Regras de negócio e queries ficam presas nas rotas (`/categories` misturado em `report_routes.py`); uso extensivo de `datetime.utcnow()` (Python 3.12+) e `Model.query.get()` (SQLAlchemy 2.0). |
| 4 | **MEDIUM** | **Queries N+1 em listagens e relatórios** | `routes/task_routes.py:41-56`, `routes/report_routes.py:15-68, 161-165`, `routes/user_routes.py:14-24` | Busca `User` e `Category` dentro de loops por task, faz `COUNT` por categoria em loop e 12+ queries sequenciais no resumo. |
| 5 | **MEDIUM** | **Duplicação da lógica de atraso e `except:` genérico (bare except)** | `routes/task_routes.py:30-39, 63, 70-79`, `routes/user_routes.py:172-181`, `utils/helpers.py` | Cálculo de `overdue` copiado em 6 lugares apesar de existir `Task.is_overdue()`; `except:` engole erros silenciosamente; helpers definidos nunca são usados. |
| 6 | **LOW** | **Imports não utilizados e código morto** | `app.py:7`, `models/task.py:3`, `routes/*.py`, `utils/helpers.py:3-7` | `os`, `sys`, `json`, `time`, `math`, `hashlib` e funções utilitárias não usadas aumentam o ruído do código. |
| 7 | **LOW** | **Python não idiomático, magic numbers e `debug=True` fixo** | `models/task.py:40-59`, `routes/task_routes.py:141, 210`, `app.py:34` | `type(tags) == list` em vez de `isinstance`, `if ... return True else return False`, constantes inline e debug hardcoded. |

---

## Construção da Skill

### Decisões de Design e Estrutura

A skill foi construída seguindo a especificação do **Antigravity** em `.agents/skills/refactor-arch/` utilizando **Progressive Disclosure**: o arquivo principal `SKILL.md` define o fluxo rigoroso em 3 fases sequenciais (Análise → Auditoria com pausa obrigatória → Refatoração MVC com validação), delegando o conhecimento detalhado para 5 arquivos Markdown em `references/`:

```text
.agents/skills/refactor-arch/
├── SKILL.md                                 # Prompt principal com as 3 fases e regras de parada/validação
└── references/
    ├── project-analysis.md                  # Heurísticas para detecção de linguagem, framework, DB e arquitetura
    ├── anti-patterns-catalog.md             # Catálogo de 12 anti-patterns (CRITICAL → LOW) + APIs deprecated
    ├── audit-report-template.md             # Template padronizado do relatório da Fase 2
    ├── mvc-architecture-guidelines.md       # Regras das camadas MVC e adaptação por maturidade do projeto
    └── refactoring-playbook.md              # 10 padrões concretos antes/depois (Python/Flask e Node.js/Express)
```

### Catálogo de Anti-Patterns (12 entradas)

1. `[CRITICAL]` SQL Injection
2. `[CRITICAL]` Hardcoded Credentials & Sensitive Data Exposure
3. `[CRITICAL]` Weak or Broken Cryptography & Insecure Auth
4. `[CRITICAL]` God Class / God Module
5. `[HIGH]` Fat Routes / Layer Responsibility Violation (MVC & SOLID)
6. `[HIGH]` Global Mutable State & Tight Coupling (No DI)
7. `[HIGH]` Deprecated API Usage (`datetime.utcnow()`, `Model.query.get()`, `new Buffer()`, `url.parse()`, `@app.before_first_request`, etc.)
8. `[HIGH]` Missing Centralized Error Handling & Transaction Safety
9. `[MEDIUM]` N+1 Query Problem & Redundant Queries
10. `[MEDIUM]` Code Duplication & Missing Input Validation
11. `[LOW]` Magic Numbers, Hardcoded Strings & Debug Config
12. `[LOW]` Poor Naming, Dead Code & Unstructured Logging

### Garantia de Agnosticismo de Tecnologia

- **Fase 1** usa uma matriz multi-stack (Python, Node.js, Java, Go, Ruby, PHP, C#) baseada em manifestos e imports, sem assumir nenhuma linguagem previamente.
- **Fase 2** define anti-patterns por conceito arquitetural/segurança com sinais de detecção em múltiplas linguagens (incluindo APIs deprecated específicas de cada ecossistema).
- **Fase 3** descreve responsabilidades e fluxo de dependências MVC de forma abstrata e fornece mapeamentos idiomáticos (Blueprints/Controllers em Flask; Routers/Controllers com DI em Express), além de regras de adaptação tanto para monolitos quanto para projetos parcialmente organizados.
- A mesma pasta `.agents/skills/refactor-arch/` foi copiada sem nenhuma alteração entre os 3 projetos.

### Desafios Encontrados e Soluções

- **Compatibilidade retroativa vs. segurança:** Em `code-smells-project`, todos os endpoints públicos originais foram preservados com o mesmo contrato JSON, mas endpoints backdoor críticos sem autenticação (`/admin/query` e `/admin/reset-db`) foram removidos e documentados no resumo da Fase 3.
- **Eliminação completa de avisos deprecated no Projeto 3:** Ao rodar a validação do `task-manager-api` com `warnings.simplefilter("error", DeprecationWarning)`, garantimos que nenhum uso de `datetime.utcnow()` ou `Model.query.get()` restou em `models/`, `controllers/`, `services/`, `utils/` ou `seed.py`.
- **Diferença de maturidade entre projetos Python:** A skill adaptou a Fase 3 sem reescrever desnecessariamente o que já funcionava no `task-manager-api` (preservando `models/`, `routes/`, `services/` e `seed.py`), enquanto introduziu `config/`, `controllers/`, `middlewares/` e separou `routes/category_routes.py`.

---

## Resultados

### Resumo das Auditorias (Fase 2)

| Projeto | Stack | Arquivos | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `code-smells-project` | Python + Flask 3.1.1 (SQLite3) | 4 | 4 | 3 | 2 | 2 | **11** | [reports/audit-project-1.md](reports/audit-project-1.md) |
| `ecommerce-api-legacy` | Node.js + Express 4.18.2 (SQLite3) | 3 | 3 | 3 | 2 | 2 | **10** | [reports/audit-project-2.md](reports/audit-project-2.md) |
| `task-manager-api` | Python + Flask 3.0.0 + SQLAlchemy | 11 | 2 | 3 | 2 | 2 | **9** | [reports/audit-project-3.md](reports/audit-project-3.md) |

### Comparação Antes / Depois da Estrutura

#### Projeto 1 — `code-smells-project`
```text
ANTES:                           DEPOIS (MVC):
code-smells-project/             code-smells-project/
├── app.py                       ├── app.py (composition root)
├── controllers.py (292 linhas)  ├── database.py (request-scoped via flask.g)
├── models.py (314 linhas)       ├── config/settings.py
├── database.py (global conn)    ├── middlewares/error_handler.py
└── requirements.txt             ├── models/ (produto, usuario, pedido, health)
                                 ├── controllers/ (produto, usuario, pedido, relatorio, health)
                                 ├── views/ (produto, usuario, pedido, relatorio, system)
                                 └── requirements.txt
```

#### Projeto 2 — `ecommerce-api-legacy`
```text
ANTES:                           DEPOIS (MVC):
ecommerce-api-legacy/src/        ecommerce-api-legacy/src/
├── app.js                       ├── app.js (composition root com DI)
├── AppManager.js (God Class)    ├── config/ (settings.js, database.js)
└── utils.js (globais + crypto)  ├── middlewares/errorHandler.js
                                 ├── services/ (CryptoService, PaymentService, CacheService)
                                 ├── models/ (User, Course, Enrollment, Payment, AuditLog)
                                 ├── controllers/ (Checkout, Report, User)
                                 └── views/ (checkoutRoutes, reportRoutes, userRoutes)
```

#### Projeto 3 — `task-manager-api`
```text
ANTES:                           DEPOIS (MVC completo):
task-manager-api/                task-manager-api/
├── app.py (configs hardcoded)   ├── app.py (composition root)
├── database.py                  ├── database.py
├── seed.py (datetime.utcnow)    ├── seed.py (utc_now)
├── models/ (MD5 + senha exp.)   ├── config/settings.py
├── routes/ (Fat Routes + mix)   ├── middlewares/error_handler.py
├── services/ (SMTP hardcoded)   ├── models/ (werkzeug hash, sem senha em to_dict)
└── utils/ (código morto)        ├── controllers/ (task, user, category, report)
                                 ├── routes/ (task, user, category, report — enxutas)
                                 ├── services/notification_service.py (via env)
                                 └── utils/helpers.py (limpo e reutilizado)
```

### Checklist de Validação (3 Projetos)

| Item de Validação | Projeto 1 | Projeto 2 | Projeto 3 |
|---|:---:|:---:|:---:|
| **Fase 1:** Linguagem, framework, domínio e contagem de arquivos corretos | [x] | [x] | [x] |
| **Fase 2:** Relatório segue o template, com arquivo/linha exatos e ordem CRITICAL → LOW | [x] | [x] | [x] |
| **Fase 2:** Mínimo de 5 findings identificados (11 / 10 / 9) | [x] | [x] | [x] |
| **Fase 2:** Detecção de APIs deprecated incluída (quando aplicável) | [x] | [x] | [x] |
| **Fase 2:** Pausa obrigatória e confirmação humana antes da Fase 3 | [x] | [x] | [x] |
| **Fase 3:** Estrutura MVC com `config`, `models`, `views`/`routes`, `controllers`, `middlewares` e entry point | [x] | [x] | [x] |
| **Fase 3:** Aplicação inicia sem erros | [x] | [x] | [x] |
| **Fase 3:** Endpoints originais respondem corretamente | [x] | [x] | [x] |

### Logs de Validação das Aplicações Refatoradas

**Projeto 1 (`code-smells-project`):**
```text
2026-12-25 14:10:37,694 [INFO] controllers.produto_controller: Listando 10 produtos
2026-12-25 14:10:37,708 [INFO] controllers.produto_controller: Produto criado com ID: 11
2026-12-25 14:10:37,721 [INFO] controllers.produto_controller: Produto 11 atualizado
2026-12-25 14:10:37,732 [INFO] controllers.produto_controller: Produto 11 deletado
2026-12-25 14:10:38,020 [INFO] controllers.usuario_controller: Usuário criado: ana@loja.com
2026-12-25 14:10:38,284 [INFO] controllers.usuario_controller: Login bem-sucedido: ana@loja.com
2026-12-25 14:10:38,288 [WARNING] controllers.usuario_controller: Tentativa de login falhou para: admin@loja.com' OR '1'='1
2026-12-25 14:10:38,297 [INFO] controllers.pedido_controller: Pedido 1 criado para usuário 4
2026-12-25 14:10:38,318 [INFO] controllers.pedido_controller: Status do pedido 1 atualizado para aprovado
ALL PROJECT 1 VALIDATIONS PASSED!
```

**Projeto 2 (`ecommerce-api-legacy`):**
```text
[PAYMENT] Processando pagamento de 497 no cartão ****-****-****-4444
[CACHE] Armazenando chave: last_checkout_2
[PAYMENT] Processando pagamento de 997 no cartão ****-****-****-4444
ALL PROJECT 2 VALIDATIONS PASSED!
```

**Projeto 3 (`task-manager-api`):**
```text
2026-12-25 14:17:43,737 [INFO] controllers.task_controller: Task criada: 11 - Nova tarefa teste
2026-12-25 14:17:43,753 [INFO] controllers.task_controller: Task atualizada: 11
2026-12-25 14:17:43,773 [INFO] controllers.task_controller: Task deletada: 11
2026-12-25 14:17:44,299 [INFO] controllers.user_controller: Usuário criado: 4 - Teste
2026-12-25 14:17:44,323 [INFO] controllers.user_controller: Usuário deletado: 4
Seed concluído com sucesso!
  3 usuários
  4 categorias
  10 tasks
ALL PROJECT 3 VALIDATIONS PASSED (ZERO DEPRECATION WARNINGS)!
```

### Observações sobre Comportamento entre Stacks

- **Python/Flask (monolito vs. parcialmente organizado):** A skill adaptou o estilo de persistência (SQLite puro com `flask.g` no Projeto 1; SQLAlchemy 2.0 com `joinedload` e `db.session.get` no Projeto 3) mantendo a mesma disciplina de camadas MVC e tratamento centralizado de erros.
- **Node.js/Express:** A mesma skill converteu uma God Class baseada em callbacks aninhados para uma arquitetura orientada a injeção de dependência com `async/await`, `crypto.scrypt` e transações SQLite, demonstrando independência de linguagem.

---

## Como Executar

### Pré-requisitos

- **Ferramenta agêntica:** Antigravity (com descoberta automática de skills em `.agents/skills/refactor-arch/SKILL.md`)
- **Python 3.10+** (para `code-smells-project` e `task-manager-api`)
- **Node.js 18+** e `npm` (para `ecommerce-api-legacy`)

### Invocando a Skill nos Projetos

Em qualquer um dos 3 projetos (`code-smells-project/`, `ecommerce-api-legacy/` ou `task-manager-api/`), a skill está instalada em `.agents/skills/refactor-arch/SKILL.md`. Basta abrir o projeto no Antigravity e solicitar a execução da skill `refactor-arch` (ex.: `"Execute a skill refactor-arch neste projeto"`).

### Executando e Validando as Aplicações Refatoradas

```bash
# Projeto 1 — code-smells-project (Python/Flask)
cd code-smells-project
pip install -r requirements.txt
python app.py
# Testar: GET http://localhost:5000/health e GET http://localhost:5000/produtos

# Projeto 2 — ecommerce-api-legacy (Node.js/Express)
cd ecommerce-api-legacy
npm install
npm start
# Testar os endpoints com ecommerce-api-legacy/api.http (POST /api/checkout, GET /api/admin/financial-report, DELETE /api/users/1)

# Projeto 3 — task-manager-api (Python/Flask + SQLAlchemy)
cd task-manager-api
pip install -r requirements.txt
python seed.py
python app.py
# Testar: GET http://localhost:5000/health, GET http://localhost:5000/tasks e GET http://localhost:5000/reports/summary
```
