from decimal import Decimal


""" Categories Payloads """
def make_category_payload(
        *,
        name: str = "Test Category",
        slug: str = "test-category",
) -> dict:
    return {
        "name": name,
        "slug": slug,
    }


def make_update_category_payload(
        *,
        name: str = "Test Update Category",
        slug: str = "test-update-category",
) -> dict:
    return {
        "name": name,
        "slug": slug,
    }


""" Cart Payloads """
def make_cart_payload(
        *,
        product_id: int,
        quantity: int = 5,
) -> dict:
    return {
        "product_id": product_id,
        "quantity": quantity,
    }


def make_update_cart_item_payload(
        quantity: int = 3,
) -> dict:
    return {
        "quantity": quantity,
    }


""" Product Payloads """
def make_product_payload(
        *,
        name: str = "Test product",
        description: str = "Product for testing",
        category_id: int,
        price: str | Decimal = "1000.00",
        stock: int = 30,
        is_active: bool = True,
) -> dict:
    return {
        "name": name,
        "description": description,
        "category_id": category_id,
        "price": str(price),
        "stock": stock,
        "is_active": is_active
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