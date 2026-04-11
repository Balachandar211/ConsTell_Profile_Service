from typing import Optional
from sqlmodel import Session, select, func
import strawberry
from .permissions import IsAuthService
from .user_type import CreateUserInput, UpdateUserInput, UserProfileType
from .models import UserProfile
from .email_service import send_email, render_template
from .supabase_services import delete_from_supabase

@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthService])
    async def create_user(self, data: CreateUserInput, info: strawberry.Info) -> UserProfileType:
        await data.validate()
        
        session: Session = info.context["session"]
        
        raw_data = strawberry.asdict(data)

        normalized_data = {
            key: (value if value != "" else None) for key, value in raw_data.items()
        }

        db_user = UserProfile(**normalized_data)

        with session.begin():
            session.add(db_user)

        session.refresh(db_user)

        await send_email(
            Subject="Welcome to ConsTell!",
            recepients=[db_user.email],
            message= render_template("welcome_email.html", user_name=db_user.username)
        )
        
        return db_user

    @strawberry.mutation
    async def update_user(self, data: UpdateUserInput, info: strawberry.Info) -> Optional[UserProfileType]:
        
        await data.validate()

        request = info.context.get("request")
        
        username = str(request.headers.get("x-user-name"))

        session: Session = info.context["session"]

        with session.begin():
            stmt = select(UserProfile).where(
                func.lower(UserProfile.username) == func.lower(username)
            )

            db_user = session.exec(stmt).one_or_none()

            if not db_user:
                return None
                
            update_data = strawberry.asdict(data)
            
            for key, value in update_data.items():
                if value is not strawberry.UNSET:
                    setattr(db_user, key, value)
                    
        session.refresh(db_user)
        
        return db_user
    
    @strawberry.mutation(permission_classes=[IsAuthService])
    async def delete_user(self, username: str, info: strawberry.Info) -> bool:
        session: Session = info.context["session"]

        with session.begin():
            stmt = select(UserProfile).where(
                func.lower(UserProfile.username) == func.lower(username)
            )

            db_user = session.exec(stmt).one_or_none()

            profile_picture_url = db_user.profile_picture

            if profile_picture_url:
                await delete_from_supabase(profile_picture_url.split('ConsTellMedia/')[-1])

            if not db_user:
                return False
                
            session.delete(db_user)
        
        return True