from datetime import datetime

from sqlalchemy import (
    Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text, func,
)
from sqlalchemy.orm import relationship

from app.database import Base


# ---------- Chat ----------

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True)
    session_id = Column(String(100), nullable=False, index=True)
    message = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    rating = Column(Integer, nullable=True)


# ---------- PakShop demo ----------

class Job(Base):
    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True)
    status = Column(String(20), nullable=False)
    result = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(20), primary_key=True)
    customer_name = Column(String(100), nullable=False)
    product = Column(String(200), nullable=False)
    status = Column(String(20), nullable=False)
    order_date = Column(Date, nullable=False)
    delivered_date = Column(Date, nullable=True)


# ---------- Knowledge (RAG) ----------

class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True)
    business = Column(String(50), nullable=False, index=True)
    source = Column(String(200), nullable=False)
    heading = Column(String(200), nullable=False)
    text = Column(Text, nullable=False)
    embedding = Column(Text, nullable=False)
    embedding_model = Column(String(200), nullable=False)
    created_at = Column(DateTime, server_default=func.now())


# ---------- Store catalog and orders ----------

class Product(Base):
    __tablename__ = "products"

    id = Column(String(80), primary_key=True)
    business = Column(String(50), index=True, nullable=False)
    name = Column(String(120), nullable=False)
    category = Column(String(80), nullable=False)
    size_value = Column(Float, nullable=True)
    size_unit = Column(String(10), nullable=True)
    price = Column(Integer, nullable=True)
    in_stock = Column(Boolean, nullable=False, default=True)
    aliases = Column(Text, nullable=False, default="")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class OrderQuote(Base):
    __tablename__ = "order_quotes"

    id = Column(String(36), primary_key=True)
    business = Column(String(50), index=True, nullable=False)
    session_id = Column(String(100), index=True, nullable=False)
    items = Column(Text, nullable=False)
    total = Column(Integer, nullable=False)              # items + delivery
    address = Column(String(250), nullable=True)
    delivery_fee = Column(Integer, nullable=True)        # None: dukaan batayegi
    expires_at = Column(DateTime, nullable=False)
    order_id = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class StoreOrder(Base):
    __tablename__ = "store_orders"

    id = Column(String(20), primary_key=True)
    business = Column(String(50), index=True, nullable=False)
    session_id = Column(String(100), index=True, nullable=False)
    quote_id = Column(String(36), unique=True, nullable=False)
    customer_name = Column(String(80), nullable=False)
    phone = Column(String(20), nullable=False)
    address = Column(String(250), nullable=True)
    delivery_fee = Column(Integer, nullable=True)
    total = Column(Integer, nullable=False)              # items + delivery
    status = Column(String(20), nullable=False, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    items = relationship(
        "StoreOrderItem", back_populates="order", cascade="all, delete-orphan"
    )


class StoreOrderItem(Base):
    __tablename__ = "store_order_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(20), ForeignKey("store_orders.id"), index=True, nullable=False)
    product_id = Column(String(80), nullable=False)
    name = Column(String(120), nullable=False)
    size = Column(String(20), nullable=True)
    unit_price = Column(Integer, nullable=False)
    quantity = Column(Integer, nullable=False)
    line_total = Column(Integer, nullable=False)

    order = relationship("StoreOrder", back_populates="items")
