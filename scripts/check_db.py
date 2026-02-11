"""Quick DB check script."""
import asyncio
import sys
import logging
from pathlib import Path

# Suppress SQLAlchemy logs
logging.disable(logging.WARNING)

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import AsyncSessionLocal, init_db
from app.models.product import Product
from app.catalog.mock_data import get_mock_products
from sqlalchemy import select


async def check_and_seed():
    await init_db()
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Product))
        products = result.scalars().all()
        print(f"Products in DB: {len(products)}")
        
        if len(products) == 0:
            print("Database is empty. Seeding...")
            mock_products = get_mock_products()
            for product_data in mock_products:
                product = Product(**product_data)
                session.add(product)
            await session.commit()
            print(f"Seeded {len(mock_products)} products!")
        else:
            for p in products[:5]:
                print(f"  - {p.name} ({p.category}) ${p.price}")


asyncio.run(check_and_seed())
