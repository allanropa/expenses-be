from calendar import monthrange
from datetime import date, timedelta
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.recurring_schemas import RecurringPaymentCreate, RecurringPaymentUpdate
from app.domain.money import normalize_amount
from app.models.ledger import Account
from app.models.recurring import RecurringPayment
from app.services.ledger import get_owned_account, get_owned_category
from app.services.cards import get_owned_card, supported_currency


def _account_for(payment: RecurringPayment, db: Session, user_id: int) -> Account:
    account_id = payment.source_account_id if payment.transaction_type == "expense" else payment.destination_account_id
    if account_id is None:
        raise HTTPException(status_code=422, detail="La recurrencia no tiene una cuenta válida")
    account = get_owned_account(db, user_id, account_id)
    if account.is_archived:
        raise HTTPException(status_code=422, detail="La cuenta de la recurrencia está archivada")
    return account


def _safe_date(year: int, month: int, day: int) -> date:
    return date(year, month, min(day, monthrange(year, month)[1]))


def _next_occurrence(payment: RecurringPayment, current: date) -> date | None:
    if payment.frequency == "weekly":
        days = (payment.weekday - current.weekday()) % 7
        return current + timedelta(days=days)
    if payment.frequency == "monthly":
        candidate = _safe_date(current.year, current.month, payment.day_of_month or 1)
        if candidate < current:
            if current.month == 12:
                candidate = _safe_date(current.year + 1, 1, payment.day_of_month or 1)
            else:
                candidate = _safe_date(current.year, current.month + 1, payment.day_of_month or 1)
        return candidate
    candidate = _safe_date(current.year, payment.month or 1, payment.day_of_month or 1)
    if candidate < current:
        candidate = _safe_date(current.year + 1, payment.month or 1, payment.day_of_month or 1)
    return candidate


def _first_occurrence(payment: RecurringPayment) -> date:
    return _next_occurrence(payment, payment.start_date) or payment.start_date


def create_recurring(db: Session, user_id: int, payload: RecurringPaymentCreate) -> RecurringPayment:
    currency = _currency_for_payload(db, user_id, payload)
    get_owned_category(db, user_id, payload.category_id)
    amount = normalize_amount(payload.amount, currency)
    payment = RecurringPayment(
        user_id=user_id,
        transaction_type=payload.transaction_type,
        source_account_id=payload.source_account_id,
        destination_account_id=payload.destination_account_id,
        card_id=payload.card_id,
        currency=currency if payload.card_id is not None else None,
        amount=amount,
        category_id=payload.category_id,
        description=payload.description,
        frequency=payload.frequency,
        weekday=payload.weekday,
        day_of_month=payload.day_of_month,
        month=payload.month,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    db.add(payment)
    db.flush()
    return payment


def update_recurring(db: Session, user_id: int, payment: RecurringPayment, payload: RecurringPaymentUpdate) -> RecurringPayment:
    currency = _currency_for_payload(db, user_id, payload)
    get_owned_category(db, user_id, payload.category_id)
    payment.transaction_type = payload.transaction_type
    payment.source_account_id = payload.source_account_id
    payment.destination_account_id = payload.destination_account_id
    payment.card_id = payload.card_id
    payment.currency = currency if payload.card_id is not None else None
    payment.amount = normalize_amount(payload.amount, currency)
    payment.category_id = payload.category_id
    payment.description = payload.description
    payment.frequency = payload.frequency
    payment.weekday = payload.weekday
    payment.day_of_month = payload.day_of_month
    payment.month = payload.month
    payment.start_date = payload.start_date
    payment.end_date = payload.end_date
    payment.is_active = payload.is_active
    return payment


def _account_for_payload(db: Session, user_id: int, payload: RecurringPaymentCreate) -> Account:
    account_id = payload.source_account_id if payload.transaction_type == "expense" else payload.destination_account_id
    if account_id is None:
        raise HTTPException(status_code=422, detail="La recurrencia no tiene una cuenta válida")
    account = get_owned_account(db, user_id, account_id)
    if account.is_archived:
        raise HTTPException(status_code=422, detail="La cuenta de la recurrencia está archivada")
    return account


def _currency_for_payload(db: Session, user_id: int, payload: RecurringPaymentCreate) -> str:
    if payload.card_id is None:
        return _account_for_payload(db, user_id, payload).currency
    card = get_owned_card(db, user_id, payload.card_id)
    if card.is_archived:
        raise HTTPException(status_code=422, detail="La tarjeta de la recurrencia está archivada")
    currency = (payload.currency or "").upper()
    supported_currency(db, card.id, currency)
    return currency

