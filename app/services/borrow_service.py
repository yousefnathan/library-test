import logging
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.borrow import Borrow
from app.models.book import Book
from app.config import settings
from app.redis_client import cache_invalidate, invalidate_books_list, invalidate_history

logger = logging.getLogger(__name__)

async def borrow_book(db: AsyncSession, user_id: int, book_id: int) -> Borrow:
    # 1. Check Max Borrows Limit
    active_count = await db.execute(
        select(func.count()).select_from(Borrow).where(
            Borrow.user_id == user_id,
            Borrow.is_returned == False,
        )
    )
    total_borrowed = active_count.scalar_one()
    if total_borrowed >= settings.MAX_BORROWS_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Limit exceeded. You have {total_borrowed} active borrows.",
        )

    # 2. Check Book Existence
    book_result = await db.execute(select(Book).where(Book.id == book_id, Book.is_deleted == False))
    book = book_result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")

    # 3. Check Stock
    if book.available_copies <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"All copies of '{book.title}' are out of stock.",
        )

    # 4. Create Borrow Record
    borrow = Borrow(
        user_id=user_id,
        book_id=book_id,
        borrow_date=datetime.now(timezone.utc),
        due_date=datetime.now(timezone.utc) + timedelta(days=settings.DUE_DAYS),
        is_returned=False,
        fine=0.0,
    )
    db.add(borrow)
    
    # 5. Decrease Stock
    book.available_copies -= 1

    # 6. Clear Cache
    await cache_invalidate(book_id)
    await invalidate_books_list()
    await invalidate_history(user_id)

    return borrow

async def return_book(db: AsyncSession, borrow_id: int) -> Borrow:
    # 1. Fetch record
    borrow_result = await db.execute(select(Borrow).where(Borrow.id == borrow_id))
    borrow = borrow_result.scalar_one_or_none()
    
    if not borrow:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Borrow record not found")

    if borrow.is_returned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already returned")

    # 2. Update Status
    borrow.is_returned = True
    borrow.return_date = datetime.now(timezone.utc)

    # 3. Handle Fines
    # If return_date has no timezone info, we make it UTC to compare correctly
    ret_date = borrow.return_date
    if ret_date.tzinfo is None:
        ret_date = ret_date.replace(tzinfo=timezone.utc)
        
    due_date = borrow.due_date
    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)

    if ret_date > due_date:
        days_overdue = (ret_date - due_date).days
        borrow.fine = float(max(0, days_overdue) * settings.FINE_PER_DAY)

    # 4. Increase Book Stock
    book_result = await db.execute(select(Book).where(Book.id == borrow.book_id))
    book = book_result.scalar_one_or_none()
    if book:
        book.available_copies += 1
        await cache_invalidate(book.id)
        await invalidate_books_list()

    # 5. Clear History Cache
    await invalidate_history(borrow.user_id)
    
    return borrow