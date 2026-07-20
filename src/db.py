from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import os


BASE_DIR = os.path.dirname(os.path.abspath(__file__))       # .../backend/src
DB_PATH = os.path.join(os.path.dirname(BASE_DIR), "db.db")  # .../backend/db.db
engine = create_engine(f"sqlite:///{DB_PATH}", echo=True)

@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

class Base(DeclarativeBase):
    pass

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)