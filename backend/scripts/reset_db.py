import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.db.session import engine
from app.db.base import Base
import app.models  # noqa: F401


def reset_database():
    print(">> Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print(">> Recreating clean unified schema...")
    Base.metadata.create_all(bind=engine)
    print(">> Database is clean with 0 records. Ready for 100% live data!")


if __name__ == "__main__":
    reset_database()
