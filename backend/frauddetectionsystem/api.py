"""FastAPI application and Kafka producer lifecycle."""

import json
import os
from contextlib import asynccontextmanager

from aiokafka import AIOKafkaProducer
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .routers.auth_router import router as auth_router
from .routers.cards_router import router as cards_router
from .routers.settings_router import router as settings_router
from .routers.transactions_router import router as transactions_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    producer = AIOKafkaProducer(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        acks="all",
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )
    await producer.start()
    app.state.kafka_producer = producer
    try:
        yield
    finally:
        app.state.kafka_producer = None
        await producer.stop()


app = FastAPI(lifespan=lifespan)
app.include_router(auth_router)
app.include_router(cards_router)
app.include_router(transactions_router)
app.include_router(settings_router)


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok"}


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = [
        {
            "field": ".".join(
                map(
                    str,
                    error["loc"][1:]
                    if error["loc"][:1] == ("body",)
                    else error["loc"],
                )
            ),
            "type": error["type"],
        }
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})
