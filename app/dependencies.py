from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.user import User

# Standard Bearer scheme for JWT
auth_scheme = HTTPBearer(auto_error=False)

SECRET_KEY = settings.JWT_SECRET_KEY
ALGORITHM = settings.JWT_ALGORITHM

async def get_current_user(
    token: HTTPAuthorizationCredentials = Depends(auth_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Decodes the JWT token, extracts the user email (sub), 
    and retrieves the user object from the database.
    """
    if token is None or not token.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please login first.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        # Decode the JWT
        payload = jwt.decode(token.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str | None = payload.get("sub")
        
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail="Invalid token: missing subject"
            )

        # Query database for the user
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalars().first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail="User associated with this token no longer exists."
            )

        return user
        
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Session expired or invalid token. Please login again."
        )

def admin_required(current_user: User = Depends(get_current_user)) -> User:
    """
    Validation Guard: Checks if the user role is 'admin'.
    This prevents 'member' users from accessing librarian-only features.
    """
    # Fix: We handle both Enum objects and plain strings safely
    user_role = current_user.role
    if hasattr(user_role, "value"):
        user_role = user_role.value
    
    if str(user_role).lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access Denied: You do not have Librarian (Admin) privileges."
        )
    
    return current_user

def member_required(current_user: User = Depends(get_current_user)) -> User:
    """
    Validation Guard: Ensures the user is at least a registered member.
    """
    return current_user