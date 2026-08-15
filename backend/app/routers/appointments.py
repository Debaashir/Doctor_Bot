from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.appointment import Appointment
from app.models.user import User


router = APIRouter(
    prefix="/appointments",
    tags=["Appointments"],
)


# =========================================================
# SCHEMAS
# =========================================================

class AppointmentCreate(BaseModel):
    telegram_id: int
    date: datetime | None = None
    comment: str | None = None


class AppointmentStatusUpdate(BaseModel):
    status: str


class AppointmentCancel(BaseModel):
    telegram_id: int


# =========================================================
# СОЗДАНИЕ ЗАПИСИ
# =========================================================

@router.post("/")
async def create_appointment(
    data: AppointmentCreate,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(User).where(
            User.telegram_id == data.telegram_id
        )
    )

    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден",
        )

    appointment = Appointment(
        user_id=user.id,
        date=data.date or datetime.utcnow(),
        comment=data.comment,
        status="pending",
    )

    session.add(appointment)

    await session.commit()
    await session.refresh(appointment)

    return {
        "id": appointment.id,
        "user_id": appointment.user_id,
        "telegram_id": user.telegram_id,
        "date": appointment.date,
        "status": appointment.status,
        "comment": appointment.comment,
    }


# =========================================================
# ВСЕ ЗАПИСИ
# =========================================================

@router.get("/")
async def get_appointments(
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(Appointment, User)
        .join(
            User,
            Appointment.user_id == User.id,
        )
        .order_by(
            Appointment.created_at.desc()
        )
    )

    rows = result.all()

    return [
        {
            "id": appointment.id,
            "user_id": appointment.user_id,
            "date": appointment.date,
            "status": appointment.status,
            "comment": appointment.comment,
            "created_at": appointment.created_at,
            "user": {
                "id": user.id,
                "telegram_id": user.telegram_id,
                "name": user.name,
                "phone": user.phone,
                "role": user.role,
            },
        }
        for appointment, user in rows
    ]


# =========================================================
# ЗАПИСИ КОНКРЕТНОГО ПОЛЬЗОВАТЕЛЯ
# =========================================================

@router.get("/user/{telegram_id}")
async def get_user_appointments(
    telegram_id: int,
    session: AsyncSession = Depends(get_session),
):
    user_result = await session.execute(
        select(User).where(
            User.telegram_id == telegram_id
        )
    )

    user = user_result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден",
        )

    result = await session.execute(
        select(Appointment)
        .where(
            Appointment.user_id == user.id
        )
        .order_by(
            Appointment.created_at.desc()
        )
    )

    appointments = result.scalars().all()

    return [
        {
            "id": appointment.id,
            "date": appointment.date,
            "status": appointment.status,
            "comment": appointment.comment,
            "created_at": appointment.created_at,
        }
        for appointment in appointments
    ]


# =========================================================
# ИЗМЕНЕНИЕ СТАТУСА — АДМИН
# =========================================================

@router.patch("/{appointment_id}/status")
async def update_appointment_status(
    appointment_id: int,
    data: AppointmentStatusUpdate,
    session: AsyncSession = Depends(get_session),
):
    allowed_statuses = {
        "pending",
        "confirmed",
        "rejected",
        "cancelled",
    }

    if data.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Недопустимый статус",
        )

    result = await session.execute(
        select(Appointment, User)
        .join(
            User,
            Appointment.user_id == User.id,
        )
        .where(
            Appointment.id == appointment_id
        )
    )

    row = result.one_or_none()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Заявка не найдена",
        )

    appointment, user = row

    # Нельзя менять уже отменённую запись
    if appointment.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Запись уже отменена",
        )

    appointment.status = data.status

    await session.commit()
    await session.refresh(appointment)

    return {
        "id": appointment.id,
        "user_id": appointment.user_id,
        "telegram_id": user.telegram_id,
        "date": appointment.date,
        "status": appointment.status,
        "comment": appointment.comment,
    }


# =========================================================
# ОТМЕНА ЗАПИСИ КЛИЕНТОМ
# =========================================================

@router.patch("/{appointment_id}/cancel")
async def cancel_appointment_by_client(
    appointment_id: int,
    data: AppointmentCancel,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(Appointment, User)
        .join(
            User,
            Appointment.user_id == User.id,
        )
        .where(
            Appointment.id == appointment_id
        )
    )

    row = result.one_or_none()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Запись не найдена",
        )

    appointment, user = row

    # Проверяем, что запись принадлежит этому Telegram-пользователю
    if user.telegram_id != data.telegram_id:
        raise HTTPException(
            status_code=403,
            detail="Это не ваша запись",
        )

    # Можно отменять только активные записи
    if appointment.status not in {
        "pending",
        "confirmed",
    }:
        raise HTTPException(
            status_code=400,
            detail="Эту запись нельзя отменить",
        )

    appointment.status = "cancelled"

    await session.commit()
    await session.refresh(appointment)

    return {
        "id": appointment.id,
        "user_id": appointment.user_id,
        "telegram_id": user.telegram_id,
        "date": appointment.date,
        "status": appointment.status,
        "comment": appointment.comment,
    }