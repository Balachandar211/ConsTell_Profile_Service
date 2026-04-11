import strawberry
from typing import Optional
import re
import httpx
import os
from graphql import GraphQLError

EMAIL_CHECKER_API_KEY = os.getenv("EMAIL_CHECKER_API_KEY")

http_client = httpx.Client(timeout=60.0, http2=True)

@strawberry.type
class UserProfileType:
    id: int
    username: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: str
    phone_number: Optional[str] = None
    profile_picture: Optional[str] = None


async def validate_email(email: str):
    email_regex = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not re.match(email_regex, email):
        raise GraphQLError("Invalid email format provided.")
    
    try:
        response = http_client.get(
            f"http://apilayer.net/api/check",
            params={
                "access_key": EMAIL_CHECKER_API_KEY,
                "email": email,
                "smtp": 1,
                "format": 1
            }
        )
        response.raise_for_status()
        email_data = response.json()
            
    except httpx.HTTPStatusError as e:
        raise GraphQLError(f"Email service returned an error: {e.response.status_code}")
    except httpx.RequestError:
        raise GraphQLError("Email validation service is currently unreachable.")
    
    if not email_data.get("smtp_check"):
        raise GraphQLError("Email address is not valid according to SMTP checks.")
    

async def validate_phone(phone_number: str):
    if phone_number == '':
        return
    if not re.match(r"^[0-9\-\+\s]+$", phone_number):
        raise GraphQLError("Phone number can only contain numbers, spaces, and the + or - symbols.")
    
@strawberry.input
class CreateUserInput:
    username: str
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None

    async def validate(self):
        await validate_email(self.email)
            
        if self.phone_number:
            await validate_phone(self.phone_number)


@strawberry.input
class UpdateUserInput:
    email: Optional[str]  = strawberry.UNSET
    first_name: Optional[str] = strawberry.UNSET
    last_name: Optional[str] = strawberry.UNSET
    phone_number: Optional[str] = strawberry.UNSET

    async def validate(self):
        if self.email is not strawberry.UNSET:
            await validate_email(self.email)
            
        if self.phone_number is not strawberry.UNSET and self.phone_number is not None:
            await validate_phone(self.phone_number)