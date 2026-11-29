from decimal import Decimal


def make_cart_payload(
        *,
        product_id: int,
        quantity: int = 5,
) -> dict:
    return {
        "product_id": product_id,
        "quantity": quantity,
    }


def make_product_payload(
        *,
        name: str = "Футболка",
        description: str = "Черная футболка с принтом",
        category_id: int,
        price: str | Decimal = "1000.00",
        stock: int = 100,
) -> dict:
    return {
        "name": name,
        "description": description,
        "category_id": category_id,
        "price": price,
        "stock": stock,
    }


def make_update_product_payload(
        *,
        name: str = "Test Update Product",
        description: str = "Test Update Product",
        category_id: int,
        price: str | Decimal = "900.10",
        stock: int = 27,
):
    return {
        "name": name,
        "description": description,
        "category_id": category_id,
        "price": price,
        "stock": stock,
    }