"""Product model."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime

from app.database import Base


class Product(Base):
    """Product catalog model."""
    
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), index=True, nullable=False)
    price = Column(Float, nullable=False)
    stock = Column(Integer, default=0)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert product to dictionary."""
        return {
            "id": self.id,
            "sku": self.sku,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "price": self.price,
            "stock": self.stock,
            "image_url": self.image_url,
        }
    
    def format_price(self) -> str:
        """Format price as currency string."""
        return f"${self.price:,.2f}"
    
    @property
    def in_stock(self) -> bool:
        """Check if product is in stock."""
        return self.stock > 0
