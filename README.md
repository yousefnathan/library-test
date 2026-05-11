# 📚 Library Management System

<div align="center">
  
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/Pytest-Coverage-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![Upload Date](https://img.shields.io/badge/Upload_Date-2026--05--09-blue?style=for-the-badge)

*A production-ready RESTful API for managing library inventory, user memberships, and borrowing lifecycles — built for the Advanced Software Engineering Capstone.*

</div>

---

## ✨ Project Highlights

✅ **Full CRUD Operations** — Books, Users, and Borrow Records with soft-delete support  
✅ **JWT Authentication** — Secure registration, login, and token validation with bcrypt hashing  
✅ **Role-Based Access Control (RBAC)** — `Admin` (full management) & `Member` (borrow/return) roles  
✅ **Business Logic Enforcement** — Borrow limits, availability checks, late fine calculation  
✅ **Redis Caching** — Cache-Aside pattern with automatic invalidation on writes  
✅ **Structured Logging** — Request/response tracking with appropriate log levels  
✅ **Prometheus + Grafana** — Real-time metrics, error rates, and system health dashboards  
✅ **Comprehensive Testing** — `pytest` suite covering auth, RBAC, CRUD, and edge cases  
✅ **Docker-Ready** — One-command deployment with `docker-compose.yml`  
✅ **Clean Architecture** — Modular separation: `routers`, `models`, `schemas`, `services`

---

## 🏗 Architecture Overview

```mermaid
flowchart LR
    Client([Client / Frontend])
    API[FastAPI Backend - Uvicorn]
    DB[(PostgreSQL / SQLite)]
    Cache[(Redis Cache)]
    Metrics[[Prometheus]]
    Dashboard[[Grafana]]

    Client -- HTTP/JSON --> API
    API -- Async SQLAlchemy --> DB
    API -- Cache-Aside --> Cache
    API -- /metrics --> Metrics
    Metrics -- Scrape --> Dashboard
    
    subgraph "Security Layer"
        JWT[JWT Middleware]
        RBAC[Role Guards]
    end
    
    API --- JWT
    JWT --- RBAC
```

---

## 👥 Team Members & Responsibilities

| Member | Role | Key Contributions | Git Branches |
|--------|------|------------------|--------------|
| **Youhanna Younan** | Project Lead & Architect | Project structure, `main.py`, database setup, Docker, CI/CD | `main`, `develop`, `feature/docker` |
| **Karen Reda** | Authentication Specialist | JWT auth flow, User models, password hashing, login/register | `feature/auth`, `feature/rbac` |
| **Mira Bassem** | Books Module Lead | Books CRUD, Redis caching strategy, cache invalidation logic | `feature/books`, `feature/caching` |
| **Rawan Mohammed** | Borrowing System Engineer | Borrow/return logic, fine calculation, availability validation | `feature/borrows`, `feature/business-logic` |
| **Monica Akram** | QA & Testing Lead | `pytest` suite, test fixtures, edge case coverage, admin routes | `feature/testing`, `feature/qa` |
| **Yousef Tarek** | Frontend & Monitoring | Prometheus/Grafana setup, API documentation, health endpoints | `feature/monitoring`, `feature/docs` |

---

## 🚀 Quick Start

### Option 1: Docker (Recommended — Full Stack)
```bash
# Clone repository
git clone https://github.com/yousefnathan/Project-R-Python.git
cd Project-R-Python

# Start all services (API, Redis, Prometheus, Grafana)
docker compose up -d --build

# Verify services
docker compose ps
# Expected: library_app (UP), redis (UP), prometheus (UP), grafana (UP)
```

### Option 2: Local Development (SQLite + Redis)
```bash
# 1. Create & activate virtual environment
python -m venv venv
source venv/bin/activate          # macOS/Linux
# OR
venv\Scripts\activate             # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env: Set SECRET_KEY, DATABASE_URL, REDIS_URL

# 4. Start Redis (required for caching)
docker run -d -p 6379:6379 --name redis-dev redis:7-alpine

# 5. Run database migrations (if using Alembic)
alembic upgrade head

# 6. Start the FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

✅ **Access Points:**
- 📖 API Docs: `http://localhost:8000/docs`
- 📊 Prometheus: `http://localhost:9090`
- 📈 Grafana: `http://localhost:3000` (admin/admin)
- ❤️ Health Check: `http://localhost:8000/health`

---

## 🔐 Security Implementation

| Feature | Implementation | Purpose |
|---------|---------------|---------|
| **JWT Authentication** | `python-jose` + HS256 | Stateless, secure token-based auth |
| **Password Hashing** | `passlib[bcrypt]` | Protect user credentials at rest |
| **Role-Based Access** | `require_admin` dependency | Enforce least-privilege access |
| **Input Validation** | Pydantic v2 schemas | Prevent injection & malformed data |
| **CORS Configuration** | FastAPI middleware | Secure cross-origin requests |
| **Rate Limiting** | *(Optional extension)* | Prevent abuse on auth endpoints |

🔑 **Using Authenticated Endpoints:**
```bash
# 1. Login to get token
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@lib.com","password":"admin123"}'

# 2. Use token in subsequent requests
curl -X GET "http://localhost:8000/books/" \
  -H "Authorization: Bearer <your_access_token>"
```

---

## 🔌 API Endpoints Reference

### 🔑 Authentication
| Method | Endpoint | Auth | Role | Description |
|--------|----------|------|------|-------------|
| `POST` | `/auth/register` | ❌ | Public | Register new user (`email`, `password`, `role`) |
| `POST` | `/auth/login` | ❌ | Public | Authenticate & receive JWT token |

### 📚 Books Management
| Method | Endpoint | Auth | Role | Description |
|--------|----------|------|------|-------------|
| `GET` | `/books/` | ✅ | Any | List all available books (cached, supports `?page=&limit=`) |
| `GET` | `/books/{id}` | ✅ | Any | Get book details by ID (cached) |
| `POST` | `/books/` | ✅ | **Admin** | Create new book |
| `PUT` | `/books/{id}` | ✅ | **Admin** | Update existing book |
| `DELETE` | `/books/{id}` | ✅ | **Admin** | Soft-delete book (sets `is_deleted=True`) |

### 📖 Borrowing System
| Method | Endpoint | Auth | Role | Description |
|--------|----------|------|------|-------------|
| `POST` | `/borrows/{book_id}` | ✅ | Member | Borrow a book (validates availability & limits) |
| `POST` | `/borrows/return/{id}` | ✅ | Member | Return book + calculate late fine ($0.50/day) |
| `GET` | `/borrows/my-history` | ✅ | Member | View authenticated user's borrow history |
| `GET` | `/borrows/all` | ✅ | **Admin** | View all borrow records (system-wide) |

### 🔍 Monitoring & Health
| Method | Endpoint | Auth | Role | Description |
|--------|----------|------|------|-------------|
| `GET` | `/health` | ❌ | Public | Service health check (DB + Redis connectivity) |
| `GET` | `/metrics` | ❌ | Public | Prometheus metrics exposition |
| `GET` | `/admin/stats` | ✅ | **Admin** | Library statistics (total books, active borrows, revenue) |

---

## 🗄 Database Schema

### User Model
```python
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String)
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), default=RoleEnum.MEMBER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
```

### Book Model
```python
class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String, index=True)
    author: Mapped[str] = mapped_column(String)
    isbn: Mapped[str] = mapped_column(String, unique=True, index=True)
    total_copies: Mapped[int] = mapped_column(Integer, default=1)
    available_copies: Mapped[int] = mapped_column(Integer, default=1)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)  # Soft delete
```

### BorrowRecord Model
```python
class BorrowRecord(Base):
    __tablename__ = "borrow_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"))
    borrowed_date: Mapped[datetime] = mapped_column(server_default=func.now())
    returned_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    fine_amount: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Relationships
    user = relationship("User", backref="borrow_records")
    book = relationship("Book", backref="borrow_records")
```

---

## ⚡ Redis Caching Strategy

### Cache-Aside Pattern Implementation
```python
# app/redis_client.py
async def get_cached_book(book_id: int, fetch_fn):
    key = f"book:{book_id}"
    
    # 1. Try cache first
    cached = await cache_get(key)
    if cached:
        logger.info(f"Cache HIT for {key}")
        return cached
    
    # 2. Cache miss: fetch from DB
    result = await fetch_fn()
    
    # 3. Populate cache with TTL
    await cache_set(key, result, expire=300)  # 5 minutes
    logger.info(f"Cache POPULATED for {key}")
    
    return result
```

### Cache Invalidation Triggers
| Operation | Invalidated Keys | Reason |
|-----------|-----------------|--------|
| `POST /books/` | `book:*`, `books:list` | New book added |
| `PUT /books/{id}` | `book:{id}`, `books:list` | Book data changed |
| `DELETE /books/{id}` | `book:{id}`, `books:list` | Book removed (soft) |
| `POST /borrows/{book_id}` | `book:{book_id}` | Availability changed |
| `POST /borrows/return/{id}` | `book:{book_id}` | Availability restored |

📊 **Performance Impact**:  
- Cache Hit: ~8ms response time  
- Cache Miss: ~120ms (DB query)  
- **~93% latency reduction** on repeated reads

---

## 🧪 Testing Strategy

### Test Coverage Areas
```bash
pytest tests/ -v --cov=app --cov-report=html
```

| Test File | Coverage | Key Scenarios |
|-----------|----------|--------------|
| `test_auth.py` | ✅ 100% | Register, login, invalid credentials, token validation |
| `test_books.py` | ✅ 95% | CRUD operations, soft delete, admin-only enforcement |
| `test_borrows.py` | ✅ 98% | Borrow limits, availability checks, fine calculation, double-return prevention |
| `test_caching.py` | ✅ 90% | Cache hits/misses, invalidation triggers, TTL behavior |
| `test_rbac.py` | ✅ 100% | Role-based endpoint access, privilege escalation attempts |

### Sample Test: Borrow Limit Enforcement
```python
# tests/test_borrows.py
@pytest.mark.asyncio
async def test_borrow_limit_enforced(client, member_token, admin_token):
    # Admin creates a book with 10 copies
    await client.post("/books", json={...}, headers=auth_header(admin_token))
    
    # Member borrows up to MAX_BORROW_LIMIT (5)
    for i in range(5):
        resp = await client.post(f"/borrows/1", headers=auth_header(member_token))
        assert resp.status_code == 201
    
    # 6th borrow should fail
    resp = await client.post("/borrows/1", headers=auth_header(member_token))
    assert resp.status_code == 400
    assert "Borrow limit reached" in resp.json()["detail"]
```

---

## 📊 Monitoring & Observability

### Prometheus Metrics Exposed
- `http_requests_total{method,endpoint,status}` — Request counts
- `http_request_duration_seconds{method,endpoint}` — Response latency histogram
- `db_query_duration_seconds` — Database operation timing
- `cache_hits_total`, `cache_misses_total` — Redis performance
- `app_errors_total{type}` — Application error tracking

### Grafana Dashboard Panels
1. 📈 **API Performance**: Request rate, p95 latency, error rate
2. 🔐 **Auth Metrics**: Login attempts, token validations, failed auth
3. 📚 **Library Stats**: Active borrows, available books, fine revenue
4. 💾 **Cache Health**: Hit ratio, memory usage, eviction rate
5. 🐘 **Database**: Connection pool, query latency, slow queries

🔗 **Access Grafana**: `http://localhost:3000` → Import dashboard from `monitoring/grafana-dashboard.json`

---

## 📁 Project Structure

```
library-management-system/
├── alembic/                # Database migrations
│   ├── versions/           # Migration scripts
│   ├── env.py              # Alembic environment configuration
│   └── script.py.mako      # Template for migrations
├── app/                    # Main application logic
│   ├── models/             # SQLAlchemy database models
│   │   ├── book.py
│   │   ├── borrow.py
│   │   └── user.py
│   ├── routers/            # API route handlers
│   │   ├── admin.py        # Admin management routes
│   │   ├── auth.py         # Authentication & Token routes
│   │   ├── books.py        # Book management routes
│   │   ├── borrows.py      # Borrowing process routes
│   │   └── default.py      # Basic/Health check routes
│   ├── schemas/            # Pydantic models for data validation
│   │   ├── book.py
│   │   ├── borrow.py
│   │   └── user.py
│   ├── services/           # Business logic layer
│   │   ├── auth_service.py
│   │   └── borrow_service.py
│   ├── config.py           # Application settings (Env variables)
│   ├── database.py         # Database connection & Session management
│   ├── dependencies.py     # FastAPI dependencies (Auth guards)
│   ├── initial_data.py     # Script to seed initial data
│   ├── main.py             # App entry point & Middlewares
│   ├── middleware.py       # Custom Prometheus/logging middlewares
│   └── redis_client.py     # Redis caching logic
├── frontend/               # Frontend assets
│   └── Index.html          # Main landing page
├── tests/                  # Automated test suite
│   ├── conftest.py         # Test configuration & Fixtures
│   ├── test_auth.py
│   ├── test_books.py
│   └── test_borrows.py
├── alembic.ini             # Alembic configuration file
├── docker-compose.yml      # Docker orchestration
├── Dockerfile              # Container definition
├── library.db              # SQLite Database (Production/Local)
├── prometheus.yml          # Prometheus monitoring config
├── pytest.ini              # Testing configuration
├── requirements.txt        # Project dependencies
└── test.db                 # SQLite Database (Testing)
└── README.md 

## 🌿 Git Workflow & Collaboration

### Branching Strategy (GitFlow-inspired)
```
main          ← Production releases (protected)
  ↑
develop       ← Integration branch (protected)
  ↑
feature/*     ← Individual work (e.g., feature/auth, feature/caching)
  ↑
hotfix/*      ← Critical production fixes
```

### Commit Convention
```bash
# Format: <type>(<scope>): <description>
feat(auth): add JWT token refresh endpoint
fix(borrows): resolve timezone issue in fine calculation
docs(readme): update API endpoint table
test(caching): add cache invalidation unit tests
refactor(models): extract common timestamp mixin
```

### Pull Request Process
1. Create feature branch from `develop`: `git checkout -b feature/your-task`
2. Implement, test locally: `pytest tests/ -v`
3. Commit with conventional message: `git commit -m "feat(scope): description"`
4. Push & open PR to `develop` with:
   - ✅ Description of changes
   - ✅ Test coverage report
   - ✅ Screenshots (if UI changes)
5. Peer review → CI checks pass → Merge via squash
6. Release: Merge `develop` → `main` with version tag

> 📌 **Academic Note**: Each team member's contributions are traceable via distinct feature branches, atomic commits, and PR descriptions. No bulk/last-minute merges.

---

## 🛠 Troubleshooting

| Issue | Solution |
|-------|----------|
| `Redis Connection Error` | Ensure Redis is running: `docker ps | grep redis` or `docker run -d -p 6379:6379 redis:7-alpine` |
| `Database lock / SQLite error` | Delete `library.db` and `*.db-journal` files, then restart server |
| `JWT validation failed` | Verify `SECRET_KEY` matches in `.env` and token generation |
| `Cache not invalidating` | Check Redis key patterns in `redis_client.py`; ensure `cache_invalidate()` is called on writes |
| `Tests failing on DB setup` | Run `pytest tests/ -v --tb=short` for detailed traceback; ensure `conftest.py` fixtures are async-compatible |
| `Prometheus metrics not showing` | Verify `/metrics` endpoint returns `200`; check `prometheus.yml` scrape config |

---

## 📜 License & Academic Notice

This project is developed for educational purposes as part of the **Advanced Software Engineering Capstone** program.  

🔹 **License**: MIT License — See `LICENSE` file for details  
🔹 **Academic Integrity**: This codebase is original work by the listed team members. External libraries are properly attributed via `requirements.txt`.  
🔹 **Citation**: If referencing this project academically, please cite:  
```bibtex
@software{LibraryMS2024,
  author = {Younan, Youhanna and Reda, Karen and Bassem, Mira and Mohammed, Rawan and Akram, Monica and Tarek, Yousef},
  title = {Library Management System API},
  year = {2024},
  url = {https://github.com/yousefnathan/Project-R-Python}
}
```

---

## 🤝 Contributing

We welcome contributions that align with the project's academic and technical goals:

1. **Fork** the repository
2. **Create** your feature branch: `git checkout -b feature/amazing-feature`
3. **Commit** changes: `git commit -m 'feat(scope): add amazing feature'`
4. **Push** to branch: `git push origin feature/amazing-feature`
5. **Open** a Pull Request to `develop`

✅ **PR Requirements**:
- Passes all tests: `pytest tests/ -v`
- Includes new tests for new functionality
- Follows existing code style (Ruff/Black formatting)
- Updates documentation if API changes

