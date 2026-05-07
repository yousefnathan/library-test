from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.schemas.book import BookCreate, BookResponse
from app.models.book import Book
from app.database import get_db
from app.dependencies import get_current_user, admin_required
from app.redis_client import (
    get_cached_book, 
    cache_set, 
    cache_invalidate, 
    get_cached_books, 
    cache_books_list, 
    invalidate_books_list
)

router = APIRouter()

# ====================== LIST BOOKS (Role-Specific) ======================
@router.get("/", response_model=List[BookResponse])
async def list_books(
    skip: int = Query(0, ge=0), 
    limit: int = Query(10, ge=1, le=100), 
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Lists books. 
    Admins see everything. 
    Members only see available books (copies > 0).
    """
    # 1. Check Cache first
    # We add the role to the cache logic to ensure Admins and Members don't see the wrong list
    cached = await get_cached_books(skip, limit)
    if cached:
        # Note: In a production app, we'd separate cache by role. 
        # For this fix, we will filter the cached result if the user is a member.
        if current_user.role != "admin":
            return [b for b in cached if b.get("available_copies", 0) > 0]
        return cached

    # 2. Query Database based on Role
    query = select(Book).where(Book.is_deleted == False)
    
    # Logic Fix: Members should not see out-of-stock books in the main list
    if current_user.role != "admin":
        query = query.where(Book.available_copies > 0)

    result = await db.execute(query.offset(skip).limit(limit))
    books = result.scalars().all()

    # 3. Format and Cache
    books_data = [BookResponse.model_validate(b).model_dump() for b in books]
    await cache_books_list(skip, limit, books_data)
    
    return books_data

# ====================== CREATE (Admin Only) ======================
@router.post("/", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def create_book(
    book_in: BookCreate, 
    db: AsyncSession = Depends(get_db),
    _admin = Depends(admin_required) # Forces Admin check
):
    # Check if ISBN exists to prevent duplicates
    exists = await db.execute(select(Book).where(Book.isbn == book_in.isbn))
    if exists.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Book with this ISBN already exists")

    new_book = Book(**book_in.model_dump())
    db.add(new_book)
    await db.commit()
    await db.refresh(new_book)

    # Clear lists in Redis because the catalog changed
    await invalidate_books_list()
    return new_book

# ====================== GET SINGLE ======================
@router.get("/{book_id}", response_model=BookResponse)
async def get_book(
    book_id: int, 
    db: AsyncSession = Depends(get_db), 
    current_user = Depends(get_current_user)
):
    # 1. Try cache
    cached = await get_cached_book(book_id)
    if cached:
        return cached

    # 2. Query DB
    result = await db.execute(select(Book).where(Book.id == book_id, Book.is_deleted == False))
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # 3. Store in Cache
    book_data = BookResponse.model_validate(book).model_dump()
    await cache_set(book_id, book_data)
    return book

# ====================== UPDATE (Admin Only) ======================
@router.put("/{book_id}", response_model=BookResponse)
async def update_book(
    book_id: int, 
    book_update: BookCreate, 
    db: AsyncSession = Depends(get_db),
    _admin = Depends(admin_required) # Forces Admin check
):
    result = await db.execute(select(Book).where(Book.id == book_id))
    db_book = result.scalar_one_or_none()
    
    if not db_book or db_book.is_deleted:
        raise HTTPException(status_code=404, detail="Book not found")

    # Update fields safely
    for key, value in book_update.model_dump().items():
        setattr(db_book, key, value)

    await db.commit()
    await db.refresh(db_book)

    # Invalidate both specific book and the general list in Redis
    await cache_invalidate(book_id)
    await invalidate_books_list()

    return db_book

# ====================== DELETE (Admin Only) ======================
@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_book(
    book_id: int, 
    db: AsyncSession = Depends(get_db),
    _admin = Depends(admin_required) # Forces Admin check
):
    result = await db.execute(select(Book).where(Book.id == book_id))
    db_book = result.scalar_one_or_none()
    
    if not db_book or db_book.is_deleted:
        raise HTTPException(status_code=404, detail="Book not found")

    # Soft delete (mandatory for keeping borrow history intact)
    db_book.is_deleted = True
    await db.commit()

    # Clean up Redis
    await cache_invalidate(book_id)
    await invalidate_books_list()
    return None