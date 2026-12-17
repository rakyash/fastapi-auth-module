# Authentication & Authorization API (FastAPI + JWT + SQLite)

A beginner-friendly practical implementation of **Authentication** (proving *who* you are) and **Authorization** (proving *what* you are allowed to do) built with FastAPI, SQLAlchemy, SQLite, `bcrypt`, and `PyJWT`.

---

## What Is Implemented

### Project Structure

| File | Purpose |
| :--- | :--- |
| `main.py` | FastAPI app initialization, table creation, auth dependencies (`get_current_user`, `require_admin`), and the 4 API endpoints |
| `database.py` | SQLite connection (`sqlite:///./auth.db`), SQLAlchemy `engine`, `SessionLocal`, `Base`, and `get_db()` dependency |
| `models.py` | SQLAlchemy `User` ORM model mapped to the `users` table (`id`, `username`, `email`, `hashed_password`, `role`) |
| `schemas.py` | Pydantic v2 request/response validation schemas (`UserRegister`, `UserLogin`, `UserResponse`) |
| `security.py` | `bcrypt` password hashing/verification (`hash_password`, `verify_password`) and JWT creation/decoding (`create_access_token`, `decode_access_token`) |
| `test_password.py` | Standalone script to test `hash_password` and `verify_password` |
| `requirements.txt` | Python package dependencies |
| `.env` | Stores `SECRET_KEY` for signing JWTs (keep secret; do not commit to Git) |

### Key Concepts Implemented

1. **Password Hashing (`bcrypt`)**: Passwords are never stored in plain text. `hash_password()` hashes UTF-8 password bytes with a random salt (`bcrypt.gensalt()`), and `verify_password()` safely compares the login password against the stored hash.
2. **Stateless JWT Authentication (`PyJWT`)**: On login, the server signs a JWT using `HS256` and `SECRET_KEY` containing `"sub"` (username), `"role"`, and `"exp"` (30-minute expiry). Protected routes validate the `Authorization: Bearer <token>` header without storing session state on the server.
3. **Authentication vs. Authorization**:
   - `get_current_user` (**Authentication**) verifies the JWT and loads the user from SQLite, returning `401 Unauthorized` if missing, invalid, or expired.
   - `require_admin` (**Authorization**) builds on `get_current_user` and checks `current_user.role == "admin"`, returning `403 Forbidden` if a logged-in `"user"` tries to access admin-only routes.

### API Endpoints Overview

| Method & Endpoint | Auth Required | Description |
| :--- | :--- | :--- |
| `POST /register` | None | Validate user input, reject duplicates, hash password, save user in SQLite |
| `POST /login` | None | Verify credentials and issue a signed JWT access token (`expires_in: 1800` seconds) |
| `GET /profile` | Bearer JWT | Return the authenticated user's profile (without `hashed_password`) |
| `GET /admin` | Bearer JWT + `role="admin"` | Admin-only endpoint demonstrating `401` vs `403` vs `200` |

---

## HTTP Status Codes & Examples

| Status Code | Meaning | When This Project Returns It |
| :--- | :--- | :--- |
| `200 OK` | Request succeeded | Successful `POST /login`, `GET /profile`, or `GET /admin` |
| `201 Created` | Resource created | Successful `POST /register` |
| `400 Bad Request` | Invalid request logic | Password exceeds 72 UTF-8 bytes in `POST /register` |
| `401 Unauthorized` | Authentication failed | Wrong login credentials, or missing/invalid/expired JWT on `/profile` or `/admin` |
| `403 Forbidden` | Authorization failed | Authenticated user with `role: "user"` calls `GET /admin` |
| `409 Conflict` | Duplicate resource | Username or email already exists in `POST /register` |
| `422 Unprocessable Entity` | Schema validation failed | Pydantic rejects invalid email, username length outside `3–10`, password `< 8`, or invalid `role` |

### Endpoint Examples

#### 1. `POST /register`
- **Request (`201 Created`)**:
  ```json
  {
    "username": "alice",
    "email": "alice@example.com",
    "password": "Password123",
    "role": "user"
  }
  ```
- **Response (`201 Created`)**:
  ```json
  {
    "message": "User registered successfully",
    "user": {
      "id": 1,
      "username": "alice",
      "email": "alice@example.com",
      "role": "user"
    }
  }
  ```
- **Duplicate user (`409 Conflict`)**:
  ```json
  {
    "detail": "Username already exists"
  }
  ```
- **Invalid schema input (`422 Unprocessable Entity`)**, e.g. `username` shorter than 3 or longer than 10 chars, invalid email, or `role` not `"user"`/`"admin"`.

#### 2. `POST /login`
- **Request**:
  ```json
  {
    "username": "alice",
    "password": "Password123"
  }
  ```
- **Success (`200 OK`)**:
  ```json
  {
    "access_token": "<jwt_token>",
    "token_type": "bearer",
    "expires_in": 1800
  }
  ```
- **Wrong username or password (`401 Unauthorized`)**:
  ```json
  {
    "detail": "Invalid username or password"
  }
  ```

#### 3. `GET /profile` (Authentication)
- **Header**: `Authorization: Bearer <jwt_token>`
- **Success (`200 OK`)**:
  ```json
  {
    "id": 1,
    "username": "alice",
    "email": "alice@example.com",
    "role": "user"
  }
  ```
- **Missing or invalid token (`401 Unauthorized`)**:
  ```json
  {
    "detail": "Missing or invalid authentication token"
  }
  ```
- **Expired token (`401 Unauthorized`)**:
  ```json
  {
    "detail": "Token has expired"
  }
  ```

#### 4. `GET /admin` (Authorization)
- **Header**: `Authorization: Bearer <admin_jwt_token>`
- **Admin token (`200 OK`)**:
  ```json
  {
    "message": "Welcome, admin boss!",
    "user": {
      "id": 2,
      "username": "boss",
      "email": "boss@example.com",
      "role": "admin"
    }
  }
  ```
- **Normal `"user"` token (`403 Forbidden`)**:
  ```json
  {
    "detail": "Admin privileges required"
  }
  ```
- **No token or invalid token (`401 Unauthorized`)**:
  ```json
  {
    "detail": "Missing or invalid authentication token"
  }
  ```

---

## Requirements & What Each Package Is Used For

Listed in `requirements.txt`:

| Package | Used For |
| :--- | :--- |
| `fastapi` | Web framework for defining routes, dependency injection (`Depends`), HTTP exceptions, and automatic `/docs` OpenAPI UI |
| `uvicorn[standard]` | ASGI web server that runs the FastAPI application (`uvicorn main:app --reload`) |
| `sqlalchemy` | ORM and database toolkit used to define the `User` table and query SQLite cleanly in Python |
| `pydantic` | Data validation and serialization for request bodies (`UserRegister`, `UserLogin`) and response models (`UserResponse`) |
| `bcrypt` | Secure password hashing (`bcrypt.hashpw` with salt) and verification (`bcrypt.checkpw`) |
| `PyJWT` | Creating (`jwt.encode`) and verifying/decoding (`jwt.decode`) signed JWT access tokens |
| `email-validator` | Required by Pydantic's `EmailStr` type to validate email address formatting |
| `python-dotenv` | Loads environment variables such as `SECRET_KEY` from the `.env` file into `os.getenv()` |

---

## Commands You Need to Know

### 1. Virtual Environment & Dependencies (Windows PowerShell)

```powershell
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
.\venv\Scripts\Activate.ps1

# Install all project dependencies
pip install -r requirements.txt

# Check installed packages
pip list
```

### 2. Environment Setup (`SECRET_KEY`)

```powershell
# Generate a secure 64-character hex secret key
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the generated value in `.env`:
```env
SECRET_KEY=your_generated_secret_key
```

### 3. Run the Server & Helper Scripts

```powershell
# Start the API server with auto-reload
uvicorn main:app --reload

# Start server and explicitly pass .env (if needed)
uvicorn main:app --reload --env-file .env

# Run the standalone password hashing test
python test_password.py
```

Once running, open interactive API docs in your browser:
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

### 4. Test Endpoints from PowerShell (`curl.exe`)

```powershell
# Register a user
curl.exe -X POST http://127.0.0.1:8000/register -H "Content-Type: application/json" -d "{\"username\":\"alice\",\"email\":\"alice@example.com\",\"password\":\"Password123\",\"role\":\"user\"}"

# Register an admin
curl.exe -X POST http://127.0.0.1:8000/register -H "Content-Type: application/json" -d "{\"username\":\"boss\",\"email\":\"boss@example.com\",\"password\":\"Password123\",\"role\":\"admin\"}"

# Login and store JWT token
$token = (curl.exe -s -X POST http://127.0.0.1:8000/login -H "Content-Type: application/json" -d "{\"username\":\"alice\",\"password\":\"Password123\"}" | ConvertFrom-Json).access_token

# Call /profile with Bearer token (200) or without token (401)
curl.exe -i -H "Authorization: Bearer $token" http://127.0.0.1:8000/profile
curl.exe -i http://127.0.0.1:8000/profile

# Call /admin with normal user token (403)
curl.exe -i -H "Authorization: Bearer $token" http://127.0.0.1:8000/admin
```

### 5. Troubleshooting & Resetting the Database

```powershell
# Reset SQLite database (stop uvicorn first, then delete auth.db)
Remove-Item .\auth.db

# Check if port 8000 is already in use
netstat -ano | findstr :8000

# Force-stop a stuck process using port 8000 (replace <PID>)
taskkill /PID <PID> /F
```
