from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from uuid import UUID

class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: EmailStr
    password: str = Field(min_length=12,max_length=128)
    @field_validator("email")
    @classmethod
    def normalize(cls,value):
        return str(value).strip().casefold()

class Register(Credentials):
    name: str = Field(min_length=1,max_length=150)
    @field_validator("name")
    @classmethod
    def clean_name(cls,value):
        if not value.strip(): raise ValueError("Name is required")
        return value.strip()

class UserPublic(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id: UUID
    email: str
    name: str
