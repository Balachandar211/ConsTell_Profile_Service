import os
from strawberry.types import Info
from strawberry.permission import BasePermission

class IsAuthService(BasePermission):
    message = "Access denied. Only the Auth service can perform this action."

    async def has_permission(self, source, info: Info, **kwargs) -> bool:
        INTERNAL_SECRET = os.getenv("INTERNAL_SERVICE_SECRET")
        
        request = info.context["request"]
        provided_secret = request.headers.get("X-Internal-Secret")
        
        return provided_secret == INTERNAL_SECRET