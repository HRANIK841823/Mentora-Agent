
import asyncio
import json
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from app.db.session import SessionLocal
from app.modules.products.models import  Product, Category


BASE_DIR = Path(__file__).resolve().parent
PRODUCTS_FILE = BASE_DIR / "data" / "products.json"


def load_products() -> list[dict]:
    with PRODUCTS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError("products.json must contain a JSON array.")

    return data


async def seed_products() -> None:
    products_data = load_products()

    async with SessionLocal() as session:
        existing_result = await session.execute(
            select(Product.slug)
        )

        existing_slugs = set(existing_result.scalars().all())

        inserted_count = 0
        skipped_count = 0

        for item in products_data:

            slug = item["slug"]

            if slug in existing_slugs:
                skipped_count += 1
                print(f"Skipped (already exists): {slug}")
                continue

            product = Product(
                name=item["name"],
                slug=slug,
                brand=item["brand"],
                stock=item.get("stock", 0),
                price=Decimal(str(item["price"])),
                description=item.get("description"),
                specs=item.get("specs", {}),
                is_active=item.get("is_active", True),
                warranty_months=item.get("warranty_months", 12),
                category=Category(item["category"]),
            )

            session.add(product)
            existing_slugs.add(slug)
            inserted_count += 1

        try:
            await session.commit()
        except Exception:
            await session.rollback()
            raise

        print("\nProduct seeding completed.")
        print(f"Inserted: {inserted_count}")
        print(f"Skipped: {skipped_count}")
        print(f"JSON rows: {len(products_data)}")


if __name__ == "__main__":
    asyncio.run(seed_products())
