from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import DateTime
from sqlalchemy import func
from sqlalchemy import Date
from app.database import Base
from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from datetime import datetime
class Conversation(Base):

    __tablename__ = "conversations"

    id = Column(
        Integer,
        primary_key=True
    )

    session_id = Column(
        String(100),
        nullable=False,
        index=True
    )

    message = Column(
        Text,
        nullable=False
    )

    response = Column(
        Text,
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=func.now()
    )
    rating = Column(Integer, nullable=True)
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
