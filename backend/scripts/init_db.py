import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from sqlalchemy import inspect
from app.db.session import engine, ACTIVE_DATABASE_URL
from app.db.base import Base
import app.models  # noqa: F401


def init_database():
    print("=" * 60)
    print("NetGuard-Lite Database Initialization")
    print(f"Target Database URL: {ACTIVE_DATABASE_URL}")
    print("=" * 60)

    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    for table_name in table_names:
        cols = inspector.get_columns(table_name)
        col_names = [f"{col['name']} ({col['type']})" for col in cols]
        print(f"  * Table: {table_name:<20} ({len(cols)} columns) -> {', '.join(col_names[:4])} ...")

    print(f"\nSuccessfully initialized {len(table_names)} tables in NetGuard-Lite.")


if __name__ == "__main__":
    init_database()
