from app.models.appointment import Appointment
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.models.user import User
from app.routers.users import router as users_router
from app.routers.appointments import router as appointments_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield

    await engine.dispose()


app = FastAPI(
    title="Doctor AI Bot",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(appointments_router)


app.include_router(users_router)


@app.get("/")
async def root():
    return {
        "status": "ok",
        "message": "Doctor AI Bot API is running",
    }