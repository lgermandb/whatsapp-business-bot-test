"""Product catalog management and search."""

from typing import List, Optional, Dict, Any
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class ProductService:
    """Service for product catalog operations."""
    
    @staticmethod
    async def get_all_categories(db: AsyncSession) -> List[str]:
        """
        Get all unique product categories.
        
        Args:
            db: Database session
            
        Returns:
            List of category names
        """
        try:
            result = await db.execute(
                select(Product.category).distinct().order_by(Product.category)
            )
            categories = [row[0] for row in result.fetchall()]
            return categories
        except Exception as e:
            logger.error(f"Error fetching categories: {e}")
            return []
    
    @staticmethod
    async def get_products_by_category(
        db: AsyncSession,
        category: str,
        limit: int = 10
    ) -> List[Product]:
        """
        Get products in a specific category.
        
        Args:
            db: Database session
            category: Category name
            limit: Maximum number of products to return
            
        Returns:
            List of Product objects
        """
        try:
            result = await db.execute(
                select(Product)
                .where(Product.category == category)
                .where(Product.stock > 0)
                .limit(limit)
            )
            products = result.scalars().all()
            return list(products)
        except Exception as e:
            logger.error(f"Error fetching products for category {category}: {e}")
            return []
    
    @staticmethod
    async def get_product_by_id(db: AsyncSession, product_id: int) -> Optional[Product]:
        """
        Get product by ID.
        
        Args:
            db: Database session
            product_id: Product ID
            
        Returns:
            Product object or None
        """
        try:
            result = await db.execute(
                select(Product).where(Product.id == product_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error fetching product {product_id}: {e}")
            return None
    
    @staticmethod
    async def search_products(
        db: AsyncSession,
        query: str,
        limit: int = 10
    ) -> List[Product]:
        """
        Search products by name or description.
        
        Args:
            db: Database session
            query: Search query
            limit: Maximum number of results
            
        Returns:
            List of matching products
        """
        try:
            search_pattern = f"%{query}%"
            result = await db.execute(
                select(Product)
                .where(
                    (Product.name.ilike(search_pattern)) |
                    (Product.description.ilike(search_pattern))
                )
                .where(Product.stock > 0)
                .limit(limit)
            )
            products = result.scalars().all()
            return list(products)
        except Exception as e:
            logger.error(f"Error searching products with query '{query}': {e}")
            return []
    
    @staticmethod
    async def get_featured_products(
        db: AsyncSession,
        limit: int = 5
    ) -> List[Product]:
        """
        Get featured products (highest stock items).
        
        Args:
            db: Database session
            limit: Number of products to return
            
        Returns:
            List of featured products
        """
        try:
            result = await db.execute(
                select(Product)
                .where(Product.stock > 0)
                .order_by(Product.stock.desc())
                .limit(limit)
            )
            products = result.scalars().all()
            return list(products)
        except Exception as e:
            logger.error(f"Error fetching featured products: {e}")
            return []
    
    @staticmethod
    def format_product_list(products: List[Product]) -> str:
        """
        Format products as a readable list.
        
        Args:
            products: List of products
            
        Returns:
            Formatted string
        """
        if not products:
            return "No products found."
        
        lines = []
        for i, product in enumerate(products, 1):
            stock_text = f"({product.stock} in stock)" if product.stock < 10 else "✓ In Stock"
            lines.append(
                f"{i}. *{product.name}*\n"
                f"   {product.format_price()} - {stock_text}\n"
                f"   ID: {product.id}"
            )
        
        return "\n".join(lines)
    
    @staticmethod
    def format_product_detail(product: Product) -> str:
        """
        Format full product details.
        
        Args:
            product: Product object
            
        Returns:
            Formatted detail string
        """
        stock_status = "✅ In Stock" if product.in_stock else "❌ Out of Stock"
        
        return (
            f"*{product.name}*\n\n"
            f"{product.description}\n\n"
            f"💰 Price: *{product.format_price()}*\n"
            f"📦 Stock: {stock_status} ({product.stock} available)\n"
            f"🏷️ Category: {product.category}\n"
            f"🔖 SKU: {product.sku}"
        )
