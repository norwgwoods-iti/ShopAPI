from decimal import Decimal

from shopapi.models import CartModel, ProductModel


def calculate_total_amount(
        rows: list[tuple[CartModel, ProductModel]],
) -> Decimal:

    total_amount = sum(
        (
            product.price * cart.quantity
            for cart, product in rows
        ),
        start=Decimal("0.00"),
    )
    return total_amount
