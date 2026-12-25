================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.18.2 (SQLite3)
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 3 | HIGH: 3 | MEDIUM: 2 | LOW: 2

## Findings

### [CRITICAL] God Class (`AppManager`)
- **File:** `src/AppManager.js:4-141`
- **Description:** Uma única classe `AppManager` concentra inicialização do banco, DDL, seed de dados, definição de todas as rotas HTTP, validação de payloads, simulação de gateway de pagamento, criação de usuário/matrícula/pagamento/log, relatório financeiro e deleção de usuário.
- **Impact:** Violação completa de MVC e SRP; impossível testar ou evoluir qualquer domínio em isolamento.
- **Recommendation:** Separar em arquitetura MVC sob `src/`: `config/` (settings + database), `models/` (`UserModel`, `CourseModel`, `EnrollmentModel`, `PaymentModel`, `AuditLogModel`), `controllers/` (`CheckoutController`, `ReportController`, `UserController`), `views/` (routers Express), `services/` (`CryptoService`, `PaymentService`, `CacheService`) e `middlewares/errorHandler.js`.

### [CRITICAL] Hardcoded Credentials & Sensitive Card/Key Exposure in Logs
- **File:** `src/utils.js:1-7`, `src/AppManager.js:45`
- **Description:** Credenciais de banco (`dbPass: "senha_super_secreta_prod_123"`), chave de produção do gateway (`paymentGatewayKey: "pk_live_1234567890abcdef"`) e `smtpUser` estão hardcoded em `src/utils.js`. Além disso, `src/AppManager.js:45` imprime o número completo do cartão de crédito (`cc`) e a chave do gateway no `console.log`.
- **Impact:** Comprometimento imediato de credenciais e violação grave de PCI-DSS / LGPD por exposição de dados de cartão em logs.
- **Recommendation:** Mover configurações para `src/config/settings.js` lendo `process.env`, mascarar números de cartão (ex.: apenas últimos 4 dígitos) e nunca logar chaves de API.

### [CRITICAL] Broken Cryptography & Event-Loop Blocking (`badCrypto`)
- **File:** `src/utils.js:17-23`, `src/AppManager.js:68`
- **Description:** `badCrypto()` executa um loop síncrono de 10.000 iterações concatenando Base64 de 2 caracteres e trunca o resultado para 10 caracteres — não é um algoritmo criptográfico, produz colisões triviais e bloqueia a thread única do Node.js. Além disso, o usuário seed (`src/AppManager.js:18`) tem senha em texto puro `'123'`.
- **Impact:** Senhas vulneráveis a quebra instantânea e degradação de throughput por bloqueio do event loop.
- **Recommendation:** Substituir por `crypto.scrypt` (assíncrono) com salt aleatório por usuário em `src/services/CryptoService.js`.

### [HIGH] Callback Hell & Missing Transaction / Referential Integrity
- **File:** `src/AppManager.js:28-78`, `src/AppManager.js:130-137`
- **Description:** `POST /api/checkout` possui 6 níveis de callbacks aninhados e executa `INSERT` em `users`, `enrollments`, `payments` e `audit_logs` sem transação atômica. `DELETE /api/users/:id` remove o usuário sem verificar `err`, sem checar se o usuário existe e deixando matrículas e pagamentos órfãos no banco.
- **Impact:** Código frágil, difícil de manter e sujeito a dados corrompidos/órfãos em falhas parciais ou deleções.
- **Recommendation:** Encapsular `sqlite3` em camada Promise/async-await com suporte explícito a transações (`BEGIN`/`COMMIT`/`ROLLBACK`) no checkout e exclusão em cascata (ou transacional) em `DELETE /api/users/:id`.

### [HIGH] Global Mutable State & Tight Coupling (No Dependency Injection)
- **File:** `src/utils.js:9-15`, `src/AppManager.js:2, 5-8`
- **Description:** `globalCache` e `totalRevenue` são variáveis globais mutáveis em `src/utils.js` (sendo `totalRevenue` importada e nunca usada). `AppManager` instancia `new sqlite3.Database(':memory:')` diretamente no construtor sem injeção de dependência.
- **Impact:** Estado oculto compartilhado, efeitos colaterais globais e impossibilidade de injetar mocks ou bancos de teste.
- **Recommendation:** Encapsular o cache em uma instância `CacheService` injetada e passar a conexão `db` via injeção de dependência para os Models e Controllers no composition root `src/app.js`.

### [HIGH] Missing Centralized Error Handling & Inconsistent Responses
- **File:** `src/AppManager.js:35-137`, `src/app.js:1-14`
- **Description:** Não há middleware de erro do Express `(err, req, res, next)`. Erros retornam ora texto puro (`res.status(400).send("Bad Request")`), ora JSON, e diversos callbacks SQLite (ex.: linhas 92, 104, 106, 132) ignoram completamente o parâmetro `err`.
- **Impact:** Falhas silenciosas ou requisições travadas sem resposta; contratos de erro inconsistentes para clientes.
- **Recommendation:** Implementar `src/middlewares/errorHandler.js` com classe `AppError`, encaminhar erros assíncronos via `next(err)` e padronizar respostas JSON.

### [MEDIUM] N+1 Query Problem (Triple Nested Queries)
- **File:** `src/AppManager.js:80-128`
- **Description:** `GET /api/admin/financial-report` busca todos os cursos, depois para cada curso busca suas matrículas, e para cada matrícula faz 2 queries separadas (`users` e `payments`), controlando conclusão manualmente com contadores mutáveis (`coursesPending`, `enrPending`).
- **Impact:** Explosão no número de queries conforme crescem cursos e alunos, além de risco de race condition/travamento se qualquer query falhar.
- **Recommendation:** Substituir por uma única consulta SQL com `LEFT JOIN` entre `courses`, `enrollments`, `users` e `payments`, agregando o relatório em memória de forma determinística.

### [MEDIUM] Missing Input Validation & Unchecked Entity Existence
- **File:** `src/AppManager.js:29-36, 130-137`
- **Description:** O checkout faz apenas checagem básica de truthiness (`!u || !e || !cid || !cc`) sem validar formato de email, tipo numérico do `c_id` ou formato do cartão; `DELETE /api/users/:id` não valida se `:id` é numérico nem retorna 404 quando o usuário não existe.
- **Impact:** Entradas malformadas chegam ao banco de dados e deleções inexistentes retornam sucesso enganoso.
- **Recommendation:** Centralizar validação de entrada nos controllers/validators retornando HTTP 400 para dados inválidos e HTTP 404 para recursos inexistentes.

### [LOW] Poor Variable Naming (Cryptic Abbreviations)
- **File:** `src/AppManager.js:26, 29-33, 52, 89, 102`
- **Description:** Uso sistemático de nomes crípticos como `u`, `e`, `p`, `cid`, `cc`, `c`, `enr`, `enrId` e `const self = this`.
- **Impact:** Reduz a legibilidade e aumenta a chance de erros durante manutenção.
- **Recommendation:** Adotar nomes descritivos (`userName`, `email`, `password`, `courseId`, `cardNumber`, `course`, `enrollmentId`) e `async/await` eliminando `self = this`.

### [LOW] Magic Numbers, Hardcoded Strings & Unstructured Console Logging
- **File:** `src/AppManager.js:46, 68`, `src/utils.js:6, 13, 19`
- **Description:** Regra de aprovação de cartão (`"4"`), senha padrão (`"123456"`), porta `3000` e `10000` iterações estão soltos como literais; logs usam `console.log` direto.
- **Impact:** Regras de negócio ficam implícitas no código e difíceis de configurar.
- **Recommendation:** Extrair constantes nomeadas para `src/config/settings.js` e centralizar logging em um módulo utilitário.

================================
Total: 10 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
