import databases
import sqlalchemy
from datetime import datetime
from config import DATABASE_URL

database = databases.Database(DATABASE_URL)
metadata = sqlalchemy.MetaData()

speakers = sqlalchemy.Table(
    "speakers",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.Integer, primary_key=True, autoincrement=True),
    sqlalchemy.Column("name", sqlalchemy.String, unique=True, nullable=False),
    sqlalchemy.Column("embedding", sqlalchemy.LargeBinary, nullable=False),
    sqlalchemy.Column("created_at", sqlalchemy.DateTime, default=datetime.utcnow)
)

attendance_records = sqlalchemy.Table(
    "attendance_records",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.Integer, primary_key=True, autoincrement=True),
    sqlalchemy.Column("speaker_id", sqlalchemy.Integer, sqlalchemy.ForeignKey("speakers.id"), nullable=False),
    sqlalchemy.Column("event_name", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("confidence", sqlalchemy.Float, nullable=False),
    sqlalchemy.Column("timestamp", sqlalchemy.DateTime, default=datetime.utcnow)
)

def get_database() -> databases.Database:
    return database

async def init_db():
    engine = sqlalchemy.create_engine(DATABASE_URL)
    metadata.create_all(engine)
