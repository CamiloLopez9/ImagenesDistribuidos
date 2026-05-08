from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config.settings import DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME

def get_connection():
    import psycopg2
    return psycopg2.connect(
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME
    )

engine = create_engine(
    "postgresql+psycopg2://",
    creator=get_connection
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
