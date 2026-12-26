import re
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.schemas.claims import Region


class Role(StrEnum):
    ADJUSTER = "adjuster"
    SUPERVISOR = "supervisor"
    ADMIN = "admin"


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    email: str
    full_name: str
    role: Role
    regions: list[Region]
    must_change_password: bool


class UserDetail(UserProfile):
    is_active: bool


def check_email(value: str) -> str:
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ValueError("Enter a full address, such as name@example.com.")
    return value


Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, max_length=255),
    AfterValidator(check_email),
]


class UserEdit(BaseModel):
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
    ]
    role: Role
    regions: list[Region] = Field(default_factory=list)
    is_active: bool = True

    @model_validator(mode="after")
    def check_regions(self) -> Self:
        self.regions = sorted(set(self.regions))
        if self.role is not Role.ADMIN and not self.regions:
            raise ValueError("Choose at least one region. Only admins see all of them.")
        return self


class UserCreate(UserEdit):
    email: Email


class NewPassword(BaseModel):
    """Shown once. Only a hash is kept."""

    user: UserDetail
    temporary_password: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: Annotated[str, StringConstraints(min_length=12, max_length=128)]


class AuditPage(BaseModel):
    items: list["AuditEntry"]
    total: int


class AuditEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    at: datetime
    actor: str
    action: str
    resource: str
    allowed: bool
    details: dict
