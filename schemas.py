from pydantic import BaseModel,EmailStr,Field

from typing import Literal

class UserRegister(BaseModel):

    username: str = Field(min_length=3, max_length=10)

    email: EmailStr 

    password : str = Field(min_length =  8 , max_length = 72)

    role: Literal["user" ,  "admin"] = "user" 


class UserLogin(BaseModel):

    username:str

    password: str

class UserResponse(BaseModel):

    id: int
    username: str
    email: EmailStr
    role: str

    # Allow Pydantic to read fields directly from SQLAlchemy ORM model objects
    model_config = {"from_attributes": True}
