import sys
import uuid

from sqlalchemy.orm import Session

from app.db import engine
from app.orders.service import ship_order

if __name__ == "__main__":
    with Session(engine) as db:
        ship_order(db, uuid.UUID(sys.argv[1]))
    print("Shipped")
