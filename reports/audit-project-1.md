================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1 (SQLite3)
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 2 | LOW: 2

## Findings

### [CRITICAL] SQL Injection
- **File:** `models.py:28, 46-49, 56-60, 66, 90, 108-110, 125-128, 138, 147-150, 154-166, 174, 186, 190, 206, 219, 223, 275-277, 285-293`
- **Description:** Praticamente todas as consultas SQL (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) são montadas via concatenação direta de strings com entradas do usuário (`"SELECT * FROM produtos WHERE id = " + str(id)`, `email`, `senha`, `termo`, `categoria`).
- **Impact:** Permite ataque de SQL Injection trivial (bypass de autenticação no `/login`, extração de todas as tabelas ou destruição de dados).
- **Recommendation:** Substituir 100% das queries concatenadas por consultas parametrizadas com placeholders `?` do `sqlite3`.

### [CRITICAL] Unauthenticated Destructive & Arbitrary SQL Endpoints
- **File:** `app.py:48-77`
- **Description:** As rotas `POST /admin/reset-db` (apaga todas as tabelas) e `POST /admin/query` (executa qualquer comando SQL enviado no JSON) não possuem autenticação, autorização nem restrição de ambiente.
- **Impact:** Qualquer usuário na rede pode apagar o banco de dados inteiro ou executar comandos arbitrários no SQLite.
- **Recommendation:** Remover o endpoint `/admin/query` (backdoor crítico) e proteger ou restringir `/admin/reset-db` a ambientes de desenvolvimento/teste com verificação explícita de configuração.

### [CRITICAL] Hardcoded Credentials, Plaintext Passwords & Secret Exposure
- **File:** `app.py:7`, `controllers.py:289`, `models.py:78, 97, 108-110, 125-128`, `database.py:77-80`
- **Description:** `SECRET_KEY` está hardcoded como `"minha-chave-super-secreta-123"` e é exposta diretamente no payload JSON do endpoint `GET /health` (`controllers.py:289`). Senhas de usuários são armazenadas em texto puro no banco e retornadas na listagem e busca de usuários (`models.py:78, 97`).
- **Impact:** Vazamento direto da chave da aplicação e comprometimento total das credenciais de todos os usuários.
- **Recommendation:** Mover `SECRET_KEY` e configurações para `config/settings.py` via variáveis de ambiente, remover `secret_key`/`debug`/`db_path` do `/health`, aplicar hash seguro com `werkzeug.security` (`generate_password_hash`/`check_password_hash`) e nunca retornar o campo `senha` nas respostas.

### [CRITICAL] God Module / Monolithic Layer Collapse
- **File:** `models.py:1-314`, `controllers.py:1-292`, `app.py:1-88`
- **Description:** Todos os 4 domínios (`produtos`, `usuarios`, `pedidos`, `relatorios`) estão concentrados em apenas 2 arquivos monolíticos (`models.py` e `controllers.py`), enquanto `app.py` mistura boot, registro de rotas e acesso direto ao banco de dados.
- **Impact:** Alto acoplamento, impossibilidade de testar módulos isoladamente e alto risco de regressão em qualquer alteração.
- **Recommendation:** Decompor em estrutura MVC por domínio (`config/`, `models/`, `controllers/`, `views/`, `middlewares/`) com `app.py` atuando apenas como composition root.

### [HIGH] Global Mutable State & Thread-Unsafe Database Connection
- **File:** `database.py:4-11`
- **Description:** Uma única conexão global `db_connection` é aberta com `check_same_thread=False` e compartilhada indefinidamente entre todas as requisições Flask sem fechamento ou isolamento transacional.
- **Impact:** Condições de corrida sob concorrência, corrupção de cursores/transações e impossibilidade de injetar bancos isolados em testes.
- **Recommendation:** Gerenciar conexões por requisição usando `flask.g` e `app.teardown_appcontext` com contexto transacional adequado.

### [HIGH] Missing Centralized Error Handling & Layer Responsibility Violations
- **File:** `controllers.py:5-292`, `models.py:131-169, 233-270`
- **Description:** Todos os handlers repetem `try/except Exception as e: return jsonify({"erro": str(e)}), 500`, vazando mensagens internas de exceção. `health_check` (`controllers.py:265-292`) executa SQL diretamente; `models.py` mistura regras de negócio (cálculo de descontos e validação de estoque) com SQL bruto; controllers embutem notificações falsas com `print()`.
- **Impact:** Viola SRP/MVC, dificulta manutenção e expõe detalhes internos da aplicação em caso de falha.
- **Recommendation:** Criar `middlewares/error_handler.py` com exceções tipadas (`AppError`, `NotFoundError`, `ValidationError`), mover lógica de negócio para Controllers e manter Models focados em persistência.

### [HIGH] Missing Transaction Atomicity on Order Creation
- **File:** `models.py:131-169`
- **Description:** `criar_pedido` executa múltiplos `INSERT` (`pedidos`, `itens_pedido`) e `UPDATE` (`produtos.estoque`) em loops separados sem bloco explícito de rollback em caso de falha intermediária, além de reconsultar o preço de cada produto duas vezes.
- **Impact:** Em caso de erro no meio do pedido, o banco pode ficar em estado inconsistente com pedidos sem itens ou estoque incorreto.
- **Recommendation:** Executar a criação do pedido e baixa de estoque em uma transação atômica com `rollback()` em caso de erro, aproveitando os produtos já validados no primeiro passo.

### [MEDIUM] N+1 Query Problem (Triple Nested Queries)
- **File:** `models.py:171-199`, `models.py:201-231`
- **Description:** `get_pedidos_usuario` e `get_todos_pedidos` buscam os pedidos, iteram buscando `itens_pedido` um a um com `cursor2` e, dentro desse loop, buscam o nome de cada produto com `cursor3` (N * M + N + 1 queries).
- **Impact:** Degradação severa de latência conforme o volume de pedidos e itens cresce.
- **Recommendation:** Substituir os loops de queries por uma única consulta com `LEFT JOIN` entre `pedidos`, `itens_pedido` e `produtos`, agrupando os resultados em memória.

### [MEDIUM] Code Duplication & Unvalidated Query Parameters
- **File:** `models.py:171-231`, `controllers.py:23-95, 111-127`
- **Description:** A hidratação de pedidos com itens está duplicada literalmente entre `get_pedidos_usuario` e `get_todos_pedidos`; validações de produto estão duplicadas entre `criar_produto` e `atualizar_produto`; `buscar_produtos` faz `float(preco_min)` / `float(preco_max)` sem validar formato (gerando erro 500).
- **Impact:** Manutenção duplicada e respostas HTTP 500 para parâmetros de busca malformados.
- **Recommendation:** Extrair método reutilizável no `PedidoModel`, centralizar validação de produto no `ProdutoController` e validar parâmetros numéricos retornando HTTP 400.

### [LOW] Magic Numbers & Hardcoded Domain Lists
- **File:** `models.py:252-258`, `controllers.py:46-52, 239`, `app.py:8, 88`
- **Description:** Faixas de desconto (`10000`, `5000`, `1000`, `0.1`, `0.05`, `0.02`), limites de tamanho de nome (`2`, `200`), lista de categorias válidas, lista de status e `debug=True` estão espalhados inline no código.
- **Impact:** Regras de negócio ficam opacas e sujeitas a divergência entre arquivos.
- **Recommendation:** Centralizar constantes de domínio e flags de ambiente em `config/settings.py`.

### [LOW] Unstructured Print Logging & String Concatenation
- **File:** `controllers.py:8, 11, 56, 59, 104, 158, 174, 177, 206-208, 217, 245, 247`, `app.py:56, 82-85`
- **Description:** Uso extensivo de `print("..." + str(...))` para logs de operação, erros e notificações em vez do módulo padrão `logging`.
- **Impact:** Logs sem nível, timestamp ou formatação estruturada, poluindo stdout em produção.
- **Recommendation:** Substituir `print()` por `logging.getLogger(__name__)` configurado na inicialização da aplicação.

================================
Total: 11 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
