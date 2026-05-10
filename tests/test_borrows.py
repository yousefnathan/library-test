import pytest
from fastapi.testclient import TestClient

def test_borrow_book_success(client: TestClient, admin_token: str, member_token: str):
    """Verify a member can borrow a book after an admin creates it."""
    # 1. Admin creates a book first so ID 1 actually exists
    client.post(
        "/books/",
        json={"title": "Test Book", "author": "Author", "isbn": "978-123", "available_copies": 5},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    
    # 2. Now borrow it
    resp = client.post("/borrows/1", headers={"Authorization": f"Bearer {member_token}"})
    assert resp.status_code == 201
    assert resp.json()["book_id"] == 1

def test_borrow_limit_enforced(client: TestClient, admin_token: str, member_token: str):
    """Verify the 6-book limit is enforced."""
    # 1. Admin creates a book with many copies
    client.post(
        "/books/",
        json={"title": "Limit Test", "author": "Author", "isbn": "978-limit", "available_copies": 20},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    
    # 2. Member borrows 6 times
    for _ in range(6):
        client.post("/borrows/1", headers={"Authorization": f"Bearer {member_token}"})
    
    # 3. Try the 7th
    resp = client.post("/borrows/1", headers={"Authorization": f"Bearer {member_token}"})
    assert resp.status_code == 400
    assert "Limit exceeded" in resp.json()["detail"]

def test_return_book_logic(client: TestClient, admin_token: str, member_token: str):
    """Verify that returning a book works correctly."""
    # 1. Create book
    client.post(
        "/books/",
        json={"title": "Return Test", "author": "Author", "isbn": "978-return", "available_copies": 5},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    
    # 2. Borrow
    borrow_resp = client.post("/borrows/1", headers={"Authorization": f"Bearer {member_token}"})
    record_id = borrow_resp.json()["id"]
    
    # 3. Return
    return_resp = client.post(f"/borrows/return/{record_id}", headers={"Authorization": f"Bearer {member_token}"})
    assert return_resp.status_code == 200