from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictInt

class RequestModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class Register(RequestModel):
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)

class Login(RequestModel):
    email: EmailStr
    password: str = Field(min_length=1,max_length=128)
