import asyncio

from sqlalchemy import select

from app.database import async_session
from app.models.user import User, UserRole


ADMIN_TELEGRAM_ID = 8761042097


async def main():
    async with async_session() as session:
        result = await session.execute(
            select(User).where(
                User.telegram_id == ADMIN_TELEGRAM_ID
            )
        )

        user = result.scalar_one_or_none()

        if user is None:
            print("Пользователь не найден")
            return

        user.role = UserRole.ADMIN

        await session.commit()

        print(
            f"Готово: {user.name} теперь ADMIN"
        )


if __name__ == "__main__":
    asyncio.run(main())