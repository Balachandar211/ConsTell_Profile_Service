from typing import List, Optional
from sqlmodel import Session, select, func
import strawberry
from .models import UserProfile
from .user_type import UserProfileType
from .supabase_services import get_signed_url
import asyncio

@strawberry.type
class Query:
    
    @strawberry.field
    def users(self, info: strawberry.Info) -> List[UserProfileType]:
        """Fetches all users in the database."""
        session: Session = info.context["session"]
        statement = select(UserProfile)
        users = session.exec(statement).all()
        return users

    @strawberry.field
    async def user(
        self, 
        info: strawberry.Info
    ) -> Optional[UserProfileType]:
        session: Session = info.context["session"]

        request = info.context.get("request")            
        username = str(request.headers.get("x-user-name"))
            
        stmt = select(UserProfile).where(
            func.lower(UserProfile.username) == func.lower(username)
        )

        user = session.exec(stmt).one_or_none()

        profile_picture_url = user.profile_picture

        if profile_picture_url:
            signed_url, status = await get_signed_url(profile_picture_url.split('ConsTellMedia/')[-1])

            if not status:
                return signed_url
            
            user.profile_picture = signed_url

        return user
    
    @strawberry.field
    async def user_details(
        self, 
        info: strawberry.Info, 
        username: Optional[str] = None
    ) -> Optional[UserProfileType]:
        session: Session = info.context["session"]

        stmt = select(UserProfile).where(
            func.lower(UserProfile.username) == func.lower(username)
        )

        user = session.exec(stmt).one_or_none()

        profile_picture_url = user.profile_picture

        if profile_picture_url:
            signed_url, status = await get_signed_url(profile_picture_url.split('ConsTellMedia/')[-1])

            if not status:
                return signed_url
            
            user.profile_picture = signed_url

        return user

    @strawberry.field
    def user_exists(self, info: strawberry.Info, username: str) -> bool:
        session: Session = info.context["session"]
        statement = select(UserProfile).where(
            func.lower(UserProfile.username) == func.lower(username.strip())
        )
        user = session.exec(statement).first()
        session.close()
        
        return user is not None
    
    @strawberry.field
    async def users_details(
        self, 
        info: strawberry.Info, 
        usernames: List[str]
    ) -> List[UserProfileType]:
        
        if not usernames:
            return []

        session: Session = info.context["session"]
        
        lower_usernames = [u.lower() for u in usernames]
        
        stmt = select(UserProfile).where(
            func.lower(UserProfile.username).in_(lower_usernames)
        )
        users = session.exec(stmt).all()

        async def process_user_image(user):
            if user.profile_picture:
                signed_url, status = await get_signed_url(user.profile_picture.split('ConsTellMedia/')[-1])
                
                if status:
                    user.profile_picture = signed_url
                else:
                    user.profile_picture = None 
            return user

        processed_users = await asyncio.gather(*(process_user_image(user) for user in users))

        return list(processed_users)
    
    @strawberry.field
    async def search_users(
        self, 
        info: strawberry.Info, 
        term: str
    ) -> List[UserProfileType]:
        
        if not term or len(term.strip()) < 2:
            return []

        session: Session = info.context["session"]
        
        stmt = select(UserProfile).where(
            UserProfile.username.ilike(f"{term.strip()}%")
        ).limit(10)
        
        users = session.exec(stmt).all()
        
        async def process_user_image(user):
            if user.profile_picture:
                signed_url, status = await get_signed_url(user.profile_picture.split('ConsTellMedia/')[-1])
                if status:
                    user.profile_picture = signed_url
                else:
                    user.profile_picture = None
            return user

        processed_users = await asyncio.gather(*(process_user_image(user) for user in users))
        
        return list(processed_users)