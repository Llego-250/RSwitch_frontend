from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class WebhookDelivery(SQLModel, table=True):
    """One outgoing event and its delivery log."""

    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: str = Field(unique=True)
    event: str = Field(index=True)
    payload: dict = Field(default_factory=dict, sa_column=Column(JSON))
    status: str = Field(default="Pending", index=True)  # Pending | Delivered | Failed
    attempts: int = 0
    next_attempt_at: datetime = Field(default_factory=datetime.utcnow)
    response_status: Optional[int] = None
    error: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    delivered_at: Optional[datetime] = None
