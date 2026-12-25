from config.settings import DISCOUNT_TIERS
from models import pedido_model


def _calculate_discount(faturamento: float) -> float:
    for threshold, rate in DISCOUNT_TIERS:
        if faturamento > threshold:
            return faturamento * rate
    return 0.0


def gerar_relatorio_vendas() -> dict:
    stats = pedido_model.get_sales_aggregates()
    faturamento = stats["faturamento"]
    total_pedidos = stats["total_pedidos"]
    desconto = _calculate_discount(faturamento)

    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": stats["pendentes"],
        "pedidos_aprovados": stats["aprovados"],
        "pedidos_cancelados": stats["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
