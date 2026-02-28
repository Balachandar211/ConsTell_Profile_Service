from sqlmodel import create_engine
import os

DATABASE_URL = os.getenv("PROFILE_SERICE_DB_URL")
engine = create_engine(DATABASE_URL)
