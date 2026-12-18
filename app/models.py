"""SQLAlchemy models aligned with db/schema.sql."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint("country_code ~ '^[A-Z]{2}$'", name="ck_customers_country"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(Text)
    email: Mapped[str] = mapped_column(Text, unique=True)
    country_code: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    recipients: Mapped[list["Recipient"]] = relationship(back_populates="customer")
    transfers: Mapped[list["Transfer"]] = relationship(back_populates="customer")


class Recipient(Base):
    __tablename__ = "recipients"
    __table_args__ = (
        UniqueConstraint(
            "customer_id", "account_number", name="uq_recipients_customer_account"
        ),
        UniqueConstraint("id", "customer_id", name="uq_recipients_id_customer"),
        CheckConstraint("country_code ~ '^[A-Z]{2}$'", name="ck_recipients_country"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    full_name: Mapped[str] = mapped_column(Text)
    bank_name: Mapped[str] = mapped_column(Text)
    account_number: Mapped[str] = mapped_column(Text)
    country_code: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    customer: Mapped[Customer] = relationship(back_populates="recipients")
    transfers: Mapped[list["Transfer"]] = relationship(back_populates="recipient")


class Transfer(Base):
    __tablename__ = "transfers"
    __table_args__ = (
        ForeignKeyConstraint(
            ["recipient_id", "customer_id"],
            ["recipients.id", "recipients.customer_id"],
            name="fk_transfers_recipient_customer",
        ),
        CheckConstraint("amount > 0", name="ck_transfers_amount"),
        CheckConstraint("fee_amount >= 0", name="ck_transfers_fee"),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed', 'cancelled')",
            name="ck_transfers_status",
        ),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="ck_transfers_currency"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    recipient_id: Mapped[int]
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(Text, default="USD")
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(Text, default="pending")
    reference: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    customer: Mapped[Customer] = relationship(back_populates="transfers")
    recipient: Mapped[Recipient] = relationship(back_populates="transfers")
