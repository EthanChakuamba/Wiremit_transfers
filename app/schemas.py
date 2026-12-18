"""Request and response models."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _stripped(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("must not be blank")
    return cleaned


class CustomerCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)
    country_code: str = Field(pattern=r"^[A-Z]{2}$")

    @field_validator("full_name", "email")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _stripped(value)

    @field_validator("email")
    @classmethod
    def email_shape(cls, value: str) -> str:
        if value.count("@") != 1 or value.startswith("@") or value.endswith("@"):
            raise ValueError("invalid email")
        return value


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    country_code: str
    created_at: datetime


class RecipientCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    bank_name: str = Field(min_length=1, max_length=200)
    account_number: str = Field(min_length=1, max_length=64)
    country_code: str = Field(pattern=r"^[A-Z]{2}$")

    @field_validator("full_name", "bank_name", "account_number")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _stripped(value)


class RecipientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    full_name: str
    bank_name: str
    account_number: str
    country_code: str
    created_at: datetime


class TransferCreate(BaseModel):
    customer_id: int = Field(gt=0)
    recipient_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str = "USD"

    @field_validator("currency")
    @classmethod
    def usd_only(cls, value: str) -> str:
        if value != "USD":
            raise ValueError("only USD is supported")
        return value


class TransferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    recipient_id: int
    amount: Decimal
    currency: str
    fee_amount: Decimal
    status: str
    reference: str
    created_at: datetime


class CustomerReport(BaseModel):
    id: int
    full_name: str
    email: str
    transfer_count: int
    total_amount: Decimal
    total_fees: Decimal


class RecipientReport(BaseModel):
    id: int
    recipient_name: str
    country_code: str
    customer_name: str
    transfer_count: int
    total_received: Decimal


class FeeReport(BaseModel):
    id: int
    reference: str
    customer_name: str
    recipient_name: str
    amount: Decimal
    fee_amount: Decimal
    fee_ratio: Decimal
