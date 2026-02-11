"""Order model."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Enum
import enum
import json

from app.database import Base


class OrderStatus(str, enum.Enum):
    """Order status enumeration."""
    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class Order(Base):
    """Customer order model."""
    
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_phone = Column(String(20), index=True, nullable=False)
    customer_name = Column(String(200), nullable=True)
    items_json = Column(Text, nullable=False)  # JSON string of cart items
    total_amount = Column(Float, nullable=False)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING, index=True)
    payment_intent_id = Column(String(200), nullable=True, unique=True)
    payment_url = Column(String(500), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def items(self) -> list:
        """Get order items as list."""
        try:
            return json.loads(self.items_json)
        except:
            return []
    
    @items.setter
    def items(self, value: list):
        """Set order items from list."""
        self.items_json = json.dumps(value)
    
    def format_total(self) -> str:
        """Format total as currency string."""
        return f"${self.total_amount:,.2f}"
    
    def to_dict(self):
        """Convert order to dictionary."""
        return {
            "id": self.id,
            "customer_phone": self.customer_phone,
            "customer_name": self.customer_name,
            "items": self.items,
            "total_amount": self.total_amount,
            "status": self.status.value,
            "payment_intent_id": self.payment_intent_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
