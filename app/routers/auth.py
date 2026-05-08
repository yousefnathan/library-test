import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.user import UserCreate, UserLogin, Token
from app.services.auth_service import create_access_token, register_user, authenticate_user
from app.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/register", status_code=201, response_model=Token)
async def register(user: UserCreate, db: AsyncSession = Depends(get_db)):
    """Registers a new user."""
    try:
        new_user = await register_user(db, user.email, user.password, user.role)
        user_role = new_user.role.value if hasattr(new_user.role, "value") else str(new_user.role)
        token = create_access_token(data={"sub": new_user.email}, role=user_role)
        return Token(access_token=token, token_type="bearer")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[REGISTER CRASH] {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during registration")

@router.post("/login", response_model=Token)
async def login(user_credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    """Authenticates a user and returns a JWT."""
    try:
        user = await authenticate_user(db, user_credentials.email, user_credentials.password)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        # Strictly pull role from the database user object
        user_role = user.role.value if hasattr(user.role, "value") else str(user.role)
        token = create_access_token(data={"sub": user.email}, role=user_role)
        return Token(access_token=token, token_type="bearer")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[LOGIN CRASH] {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="A server error occurred during login. Check logs.")
        