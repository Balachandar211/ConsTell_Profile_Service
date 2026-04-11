from sqlmodel import SQLModel, Field


class UserProfile(SQLModel, table=True):
    id              : int | None = Field(default=None, primary_key=True)
    username        : str = Field(index=True, unique=True)
    first_name      : str | None = None
    last_name       : str | None = None
    email           : str = Field(index=True, nullable=False)
    phone_number    : str | None = None
    profile_picture : str | None = None
    