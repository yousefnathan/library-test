from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.schemas.borrow import BorrowResponse
from app.models.borrow import Borrow
from app.models.book import Book
from app.models.user import User
from app.database import get_db
from app.dependencies import get_current_user, admin_required
from app.services.borrow_service import borrow_book, return_book
from app.redis_client import get_cached_history, cache_history

router = APIRouter()

# ====================== BORROW A BOOK (Members Only) ======================
@router.post("/{book_id}", response_model=BorrowResponse, status_code=status.HTTP_201_CREATED)
async def borrow(
    book_id: int, 
    db: AsyncSession = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # BLOCK ADMIN: Librarians don't borrow books
    if current_user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Admins/Librarians cannot borrow books. Use a Member account."
        )

    borrow_record = await borrow_book(db, current_user.id, book_id)
    await db.commit()
    await db.refresh(borrow_record)
    return borrow_record

# ====================== RETURN A BOOK (Strict Validation) ======================
@router.post("/return/{borrow_id}", response_model=BorrowResponse)
async def return_borrowed_book(
    borrow_id: int, 
    db: AsyncSession = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # 1. Fetch the borrow record
    result = await db.execute(select(Borrow).where(Borrow.id == borrow_id))
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(status_code=404, detail="Borrow record not found.")

    # 2. Block Admin from returning unless they are "helping" (optional, but keep strict for now)
    if current_user.role == "admin":
         raise HTTPException(status_code=403, detail="Admins cannot perform returns via this student portal.")

    # 3. Ensure the Member owns this record
    if record.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You cannot return a book borrowed by someone else.")

    # 4. Check if already returned
    if record.return_date is not None:
        raise HTTPException(status_code=400, detail="This book has already been returned.")

    # 5. Process return via service (updates fine and return_date)
    borrow_record = await return_book(db, borrow_id)
    
    # 6. Update Book Stock (+1 copy back to library)
    book_result = await db.execute(select(Book).where(Book.id == record.book_id))
    book = book_result.scalar_one_or_none()
    if book:
        book.available_copies += 1
    
    await db.commit()
    await db.refresh(borrow_record)
    return borrow_record

# ====================== PERSONAL HISTORY (Members Only) ======================
@router.get("/my-history", response_model=List[BorrowResponse])
async def history(
    db: AsyncSession = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # BLOCK ADMIN: Admin has no personal borrow history
    if current_user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Admins do not have personal borrow history. Use /borrows/all instead."
        )

    # Try Cache
    cached = await get_cached_history(current_user.id)
    if cached:
        return cached

    # Query DB
    query = select(Borrow).where(Borrow.user_id == current_user.id)
    result = await db.execute(query)
    borrows = result.scalars().all()

    # Save to Cache
    history_data = [BorrowResponse.model_validate(b).model_dump() for b in borrows]
    await cache_history(current_user.id, history_data)
    
    return borrows

# ====================== SYSTEM HISTORY (Admin Only) ======================
@router.get("/all", response_model=List[BorrowResponse])
async def get_all_borrows(
    db: AsyncSession = Depends(get_db), 
    _admin: User = Depends(admin_required)
):
    """Librarians use this to see everyone's books."""
    query = select(Borrow)
    result = await db.execute(query)
    return result.scalars().all()