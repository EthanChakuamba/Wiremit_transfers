"""HTTP routes for customers, recipients, transfers, and the three reports."""

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db, load_named_queries
from app.fees import calculate_fee
from app.models import Customer, Recipient, Transfer
from app.schemas import (
    CustomerCreate,
    CustomerOut,
    CustomerReport,
    FeeReport,
    RecipientCreate,
    RecipientOut,
    RecipientReport,
    TransferCreate,
    TransferOut,
)

router = APIRouter()


def _customer_or_404(db: Session, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return customer


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(db: Session = Depends(get_db)) -> list[Customer]:
    return list(db.scalars(select(Customer).order_by(Customer.id)))


@router.post("/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(payload: CustomerCreate, db: Session = Depends(get_db)) -> Customer:
    customer = Customer(**payload.model_dump())
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists",
        ) from None
    db.refresh(customer)
    return customer


@router.get("/customers/{customer_id}/recipients", response_model=list[RecipientOut])
def list_recipients(customer_id: int, db: Session = Depends(get_db)) -> list[Recipient]:
    _customer_or_404(db, customer_id)
    return list(
        db.scalars(
            select(Recipient)
            .where(Recipient.customer_id == customer_id)
            .order_by(Recipient.id)
        )
    )


@router.post(
    "/customers/{customer_id}/recipients",
    response_model=RecipientOut,
    status_code=status.HTTP_201_CREATED,
)
def create_recipient(
    customer_id: int, payload: RecipientCreate, db: Session = Depends(get_db)
) -> Recipient:
    _customer_or_404(db, customer_id)
    recipient = Recipient(customer_id=customer_id, **payload.model_dump())
    db.add(recipient)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This customer already has a recipient with that account number",
        ) from None
    db.refresh(recipient)
    return recipient


@router.get("/transfers", response_model=list[TransferOut])
def list_transfers(db: Session = Depends(get_db)) -> list[Transfer]:
    return list(db.scalars(select(Transfer).order_by(Transfer.id)))


@router.get("/transfers/{transfer_id}", response_model=TransferOut)
def get_transfer(transfer_id: int, db: Session = Depends(get_db)) -> Transfer:
    transfer = db.get(Transfer, transfer_id)
    if transfer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transfer not found")
    return transfer


@router.post("/transfers", response_model=TransferOut, status_code=status.HTTP_201_CREATED)
def create_transfer(payload: TransferCreate, db: Session = Depends(get_db)) -> Transfer:
    customer = _customer_or_404(db, payload.customer_id)
    recipient = db.get(Recipient, payload.recipient_id)
    if recipient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipient not found")
    if recipient.customer_id != customer.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Recipient does not belong to this customer",
        )

    transfer = Transfer(
        customer_id=customer.id,
        recipient_id=recipient.id,
        amount=payload.amount,
        currency=payload.currency,
        fee_amount=calculate_fee(
            payload.amount, domestic=customer.country_code == recipient.country_code
        ),
        status="pending",
        reference=f"WIRE-{uuid4().hex[:12].upper()}",
    )
    db.add(transfer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not store the transfer",
        ) from None
    db.refresh(transfer)
    return transfer


def _report(db: Session, name: str) -> list[dict]:
    sql = load_named_queries()[name]
    return [dict(row) for row in db.execute(text(sql)).mappings()]


@router.get("/reports/customers", response_model=list[CustomerReport])
def report_customers(db: Session = Depends(get_db)) -> list[dict]:
    """Query (a): transfer count, amount, and fees per customer."""
    return _report(db, "customers")


@router.get("/reports/recipients", response_model=list[RecipientReport])
def report_recipients(db: Session = Depends(get_db)) -> list[dict]:
    """Query (b): recipients that have at least one transfer."""
    return _report(db, "recipients")


@router.get("/reports/fees", response_model=list[FeeReport])
def report_fees(db: Session = Depends(get_db)) -> list[dict]:
    """Query (c): completed transfers ranked by fee as a share of amount."""
    return _report(db, "fees")
