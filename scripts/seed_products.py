"""Database seeding script - loads mock products into database."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import AsyncSessionLocal, init_db
from app.models.product import Product
from app.catalog.mock_data import get_mock_products
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


async def seed_products():
    """Seed database with mock products."""
    try:
        # Initialize database
        logger.info("Initializing database...")
        await init_db()
        
        # Get mock products
        mock_products = get_mock_products()
        logger.info(f"Loading {len(mock_products)} products...")
        
        async with AsyncSessionLocal() as session:
            # Check if products already exist
            from sqlalchemy import select
            result = await session.execute(select(Product))
            existing_products = result.scalars().all()
            
            if existing_products:
                logger.warning(f"Found {len(existing_products)} existing products")
                response = input("Database already contains products. Clear and re-seed? (y/n): ")
                if response.lower() != 'y':
                    logger.info("Seeding cancelled")
                    return
                
                # Delete existing products
                for product in existing_products:
                    await session.delete(product)
                await session.commit()
                logger.info("Cleared existing products")
            
            # Add mock products
            for product_data in mock_products:
                product = Product(**product_data)
                session.add(product)
            
            await session.commit()
            logger.info(f"✅ Successfully seeded {len(mock_products)} products!")
            
            # Show summary by category
            result = await session.execute(
                select(Product.category, Product).order_by(Product.category)
            )
            
            categories = {}
            for category, product in result:
                if category not in categories:
                    categories[category] = []
                categories[category].append(product)
            
            logger.info("\n📦 Product Summary by Category:")
            for category, products in categories.items():
                logger.info(f"  {category}: {len(products)} products")
            
    except Exception as e:
        logger.error(f"Error seeding database: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("WhatsApp Seller Bot - Database Seeding")
    logger.info("=" * 60)
    asyncio.run(seed_products())
