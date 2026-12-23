import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.database import SessionLocal
from app.services.tools import get_order_status, search_policies


class OrderStatusInput(BaseModel):
    order_id: str = Field(..., description="The order ID, for example ORD-1001.")


class OrderStatusTool(BaseTool):
    name: str = "get_order_status"
    description: str = (
        "Look up a PakShop order by its order ID. Returns the product, status, order date, "
        "delivered date, days_from_order_to_delivery and days_since_delivery. Read-only."
    )
    args_schema: Type[BaseModel] = OrderStatusInput

    def _run(self, order_id: str) -> str:
        db = SessionLocal()
        try:
            return json.dumps(get_order_status(db, order_id))
        finally:
            db.close()


class PolicySearchInput(BaseModel):
    query: str = Field(
        ..., description="A short search query IN ENGLISH, for example 'delivery time policy'."
    )


class PolicySearchTool(BaseTool):
    name: str = "search_policies"
    description: str = (
        "Search PakShop's official policy documents about returns, refunds, warranty, "
        "shipping and payments. Returns the most relevant policy sections with their "
        "source file. Read-only."
    )
    args_schema: Type[BaseModel] = PolicySearchInput

    def _run(self, query: str) -> str:
        db = SessionLocal()
        try:
            return json.dumps(search_policies(db, query))
        finally:
            db.close()
