import logging
from config.settings import VALID_ORDER_STATUSES
from middlewares.error_handler import NotFoundError, ValidationError
from models import pedido_model, produto_model, usuario_model

logger = logging.getLogger(__name__)


def criar_pedido(dados: dict | None) -> dict:
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")

    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not isinstance(itens, list) or len(itens) == 0:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not usuario_model.get_by_id(usuario_id):
        raise NotFoundError("Usuário não encontrado")

    total = 0.0
    validated_items: list[dict] = []

    for item in itens:
        produto_id = item.get("produto_id")
        quantidade = item.get("quantidade", 0)
        if not produto_id or not isinstance(quantidade, int) or quantidade <= 0:
            raise ValidationError("Cada item deve ter produto_id e quantidade positiva")

        produto = produto_model.get_by_id(produto_id)
        if produto is None:
            raise ValidationError(f"Produto {produto_id} não encontrado")
        if produto["estoque"] < quantidade:
            raise ValidationError(f"Estoque insuficiente para {produto['nome']}")

        total += produto["preco"] * quantidade
        validated_items.append(
            {
                "produto_id": produto_id,
                "quantidade": quantidade,
                "preco_unitario": produto["preco"],
            }
        )

    resultado = pedido_model.create_order_transaction(usuario_id, validated_items, total)
    logger.info("Pedido %d criado para usuário %s", resultado["pedido_id"], usuario_id)
    return resultado


def listar_pedidos_usuario(usuario_id: int) -> list[dict]:
    return pedido_model.list_by_user(usuario_id)


def listar_todos_pedidos() -> list[dict]:
    return pedido_model.list_all()


def atualizar_status_pedido(pedido_id: int, dados: dict | None) -> None:
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")

    novo_status = dados.get("status", "")
    if novo_status not in VALID_ORDER_STATUSES:
        raise ValidationError("Status inválido")

    if not pedido_model.get_by_id(pedido_id):
        raise NotFoundError("Pedido não encontrado")

    pedido_model.update_status(pedido_id, novo_status)
    logger.info("Status do pedido %d atualizado para %s", pedido_id, novo_status)
