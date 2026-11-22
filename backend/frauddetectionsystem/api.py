import json 
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, UTC

from aiokafka import AIOKafkaProducer
from fastapi import FastAPI
from pydantic import BaseModel, Field

class Transaction(BaseModel):
    account_id: str = Field(min_length=1)
    amount: float
    merchant: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

producer: AIOKafkaProducer | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global producer
    producer = AIOKafkaProducer(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        acks="all",
        value_serializer=lambda value: json.dumps(value).encode("utf-8")
    )
    await producer.start()

    try:
        yield
    finally:
        await producer.stop()

app = FastAPI(lifespan=lifespan)

@app.post("/transactions", status_code=202)
async def submit_transaction(transaction: Transaction):
    if producer is None:
        raise RuntimeError("Kafka producer is not initialized")

    event_id = str(uuid.uuid4())
    event = { 
        "event_id": event_id,
        "account_id": transaction.account_id,
        "amount": transaction.amount,
        "merchant": transaction.merchant,
        "timestamp": transaction.timestamp.isoformat(),
    }

    await producer.send_and_wait(
        "transactions",
        key=transaction.account_id.encode("utf-8"),
        value=event
    )

    return {
        "event_id": event_id,
        "status": "submitted"
    }