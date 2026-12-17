import bcrypt

def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt(),
    )

    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    password_bytes = plain_password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")

    return bcrypt.checkpw(
        password_bytes,
        hashed_bytes,
    )

    # we use encode and decode because the bcrypt works with the bytes


import os
from datetime import datetime, timedelta, timezone

import jwt

# Automatically load variables from .env if python-dotenv is installed
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# Read the JWT secret from environment variables
SECRET_KEY = os.getenv("SECRET_KEY")

# Fail fast if the secret is missing
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable is not set")

# Signing algorithm
ALGORITHM = "HS256"

# Token validity: 30 minutes
ACCESS_TOKEN_EXPIRE_MINUTES = 30


# Create JWT access token
def create_access_token(data: dict) -> str:

    # Make a copy so the original dictionary is not modified
    to_encode = data.copy()

    # Calculate token expiration time
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    # Add expiration claim
    to_encode.update({"exp": expire})

    # Generate and sign JWT
    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt


# Verify and decode a JWT access token (stateless authentication)
def decode_access_token(token: str) -> dict:
    # Verifies both the HMAC signature (using SECRET_KEY) and the "exp" claim
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
    )
