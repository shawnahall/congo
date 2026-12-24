from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Inventory, Product

# name, description, price in cents, stock
PRODUCTS = [
    ("Trail Backpack", "A 30 litre pack for day hikes.", 5999, 25),
    ("Desk Lamp", "Adjustable LED lamp with warm light.", 2499, 40),
    ("Coffee Grinder", "Burr grinder with 15 settings.", 7950, 12),
    ("Wireless Mouse", "Quiet clicks and a long battery life.", 1899, 100),
    ("Water Bottle", "Insulated steel, 750 ml.", 2150, 60),
    ("Limited Poster", "Numbered print. Very few left.", 3500, 1),
    ("Board Game", "A strategy game for two to four players.", 4200, 0),
]


def seed() -> None:
    with Session(engine) as session, session.begin():
        if session.scalar(select(Product).limit(1)):
            print("Products already exist, nothing to do.")
            return

        for name, description, price_cents, quantity in PRODUCTS:
            product = Product(
                name=name, description=description, price_cents=price_cents
            )
            session.add(product)
            session.flush()  # inserts the product, which assigns its ID
            session.add(Inventory(product_id=product.id, quantity=quantity))

        print(f"Added {len(PRODUCTS)} products.")


if __name__ == "__main__":
    seed()
