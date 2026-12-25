import logging
from config.settings import (
    PRODUCT_NAME_MAX_LENGTH,
    PRODUCT_NAME_MIN_LENGTH,
    VALID_CATEGORIES,
)
from middlewares.error_handler import NotFoundError, ValidationError
from models import produto_model

logger = logging.getLogger(__name__)


def _validate_produto_payload(dados: dict | None, check_category: bool = True) -> dict:
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")

    for field, label in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if field not in dados:
            raise ValidationError(f"{label} é obrigatório")

    nome = str(dados["nome"]).strip()
    descricao = str(dados.get("descricao", ""))
    categoria = str(dados.get("categoria", "geral"))

    try:
        preco = float(dados["preco"])
        estoque = int(dados["estoque"])
    except (TypeError, ValueError) as exc:
        raise ValidationError("Preço e estoque devem ser numéricos") from exc

    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < PRODUCT_NAME_MIN_LENGTH:
        raise ValidationError("Nome muito curto")
    if len(nome) > PRODUCT_NAME_MAX_LENGTH:
        raise ValidationError("Nome muito longo")
    if check_category and categoria not in VALID_CATEGORIES:
        raise ValidationError(f"Categoria inválida. Válidas: {list(VALID_CATEGORIES)}")

    return {
        "nome": nome,
        "descricao": descricao,
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }


def listar_produtos() -> list[dict]:
    produtos = produto_model.list_all()
    logger.info("Listando %d produtos", len(produtos))
    return produtos


def buscar_produto(produto_id: int) -> dict:
    produto = produto_model.get_by_id(produto_id)
    if not produto:
        raise NotFoundError("Produto não encontrado")
    return produto


def criar_produto(dados: dict | None) -> int:
    validated = _validate_produto_payload(dados, check_category=True)
    produto_id = produto_model.create(**validated)
    logger.info("Produto criado com ID: %d", produto_id)
    return produto_id


def atualizar_produto(produto_id: int, dados: dict | None) -> None:
    if not produto_model.get_by_id(produto_id):
        raise NotFoundError("Produto não encontrado")

    validated = _validate_produto_payload(dados, check_category=False)
    produto_model.update(produto_id, **validated)
    logger.info("Produto %d atualizado", produto_id)


def deletar_produto(produto_id: int) -> None:
    if not produto_model.get_by_id(produto_id):
        raise NotFoundError("Produto não encontrado")

    produto_model.delete(produto_id)
    logger.info("Produto %d deletado", produto_id)


def buscar_produtos(termo: str = "", categoria: str | None = None, preco_min_raw: str | None = None, preco_max_raw: str | None = None) -> list[dict]:
    preco_min = None
    preco_max = None
    try:
        if preco_min_raw is not None and preco_min_raw != "":
            preco_min = float(preco_min_raw)
        if preco_max_raw is not None and preco_max_raw != "":
            preco_max = float(preco_max_raw)
    except ValueError as exc:
        raise ValidationError("Parâmetros preco_min e preco_max devem ser numéricos") from exc

    return produto_model.search(termo=termo, categoria=categoria, preco_min=preco_min, preco_max=preco_max)
