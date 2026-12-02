from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column, relationship
from shopapi.db.base import Base
from sqlalchemy import ForeignKey, CheckConstraint, Numeric, String


class OrderItemModel(Base):
    __tablename__ = 'order_items'

    __table_args__ = (
        CheckConstraint("quantity > 0", name="order_item_quantity"),
        CheckConstraint("unit_price > 0", name="order_item_unit_price"),
        CheckConstraint("subtotal > 0", name="order_item_subtotal"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    order_id: Mapped[int] = mapped_column(
        ForeignKey('orders.id', ondelete="CASCADE"),
        nullable=False,
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey('products.id', ondelete="RESTRICT"),
        nullable=False,
    )

    product_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        nullable=False,
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )


    order: Mapped["OrderModel"] = relationship(
        back_populates="order_items"
    )
    product: Mapped["ProductModel"] = relationship(
        back_populates="order_items"
    )