from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from sqlalchemy.orm import Session

from database import engine, Base, get_db
import models
import schemas
from security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


# Initialize FastAPI
app = FastAPI(title="Authentication & Authorization API")

# Create database tables
Base.metadata.create_all(bind=engine)

# Reads "Authorization: Bearer <token>" without auto-raising 403 on missing header
bearer_scheme = HTTPBearer(auto_error=False)


# Reusable AUTHENTICATION dependency: proves WHO the user is
def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    auth_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise auth_error

    try:
        # Decode and verify signature + expiry (stateless auth)
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise auth_error

    username: str | None = payload.get("sub")
    if not username:
        raise auth_error

    # Confirm the user still exists in the database
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user:
        raise auth_error

    return user


# Reusable AUTHORIZATION dependency: proves WHAT the user is allowed to do
def require_admin(
    current_user: models.User = Depends(get_current_user),
) -> models.User:
    # get_current_user already handles 401 if unauthenticated;
    # here we return 403 Forbidden if authenticated but not an admin.
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


# Registration endpoint
@app.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(
    user: schemas.UserRegister,
    db: Session = Depends(get_db)
):

    # Step 1: Check whether username already exists
    existing_username = db.query(models.User).filter(
        models.User.username == user.username
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists"
        )

    # Step 2: Check whether email already exists
    existing_email = db.query(models.User).filter(
        models.User.email == user.email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists"
        )

    # Step 3: Validate password byte length for bcrypt
    if len(user.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password cannot exceed 72 bytes"
        )

    # Step 4: Hash the password
    hashed_password = hash_password(user.password)

    # Step 5: Create a new user database object
    new_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        role=user.role
    )

    # Step 6: Insert user into database
    db.add(new_user)

    # Step 7: Save changes permanently
    db.commit()

    # Step 8: Refresh to get generated database ID
    db.refresh(new_user)

    # Step 9: Return user information (never return password hash)
    return {
        "message": "User registered successfully",
        "user": schemas.UserResponse.model_validate(new_user)
    }




# Login endpoint
@app.post("/login")
def login_user(
    user: schemas.UserLogin,
    db: Session = Depends(get_db)
):

    # Step 1: Find user by username
    existing_user = db.query(models.User).filter(
        models.User.username == user.username
    ).first()

    # Step 2: Check whether user exists
    if not existing_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Step 3: Verify entered password against stored hash
    if not verify_password(
        user.password,
        existing_user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Step 4: Prepare JWT payload
    token_data = {
        "sub": existing_user.username,
        "role": existing_user.role
    }

    # Step 5: Generate JWT access token
    access_token = create_access_token(token_data)

    # Step 6: Return access token
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


# Protected AUTHENTICATION endpoint: proves WHO the user is
@app.get("/profile", response_model=schemas.UserResponse)
def get_profile(current_user: models.User = Depends(get_current_user)):
    # Returned ORM model is serialized via UserResponse (never exposes hashed_password)
    return current_user


# Protected AUTHORIZATION endpoint: proves WHAT the user is allowed to do
@app.get("/admin")
def admin_dashboard(admin_user: models.User = Depends(require_admin)):
    return {
        "message": f"Welcome, admin {admin_user.username}!",
        "user": schemas.UserResponse.model_validate(admin_user),
    }
