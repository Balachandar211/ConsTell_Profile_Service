from sqlmodel import Session, SQLModel, create_engine
import os

DATABASE_URL = os.getenv("PROFILE_SERVICE_DB_URL")

engine = create_engine(DATABASE_URL)
