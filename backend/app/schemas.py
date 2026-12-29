from datetime import datetime
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
    field_validator,
)


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PublicationIn(BaseModel):
    doi: str | None = Field(default=None, max_length=300)
    title: str = Field(min_length=3, max_length=1000)
    authors: list[str] = Field(default_factory=list)
    abstract: str | None = None
    publication_year: int | None = None
    journal: str | None = Field(default=None, max_length=500)
    url: str | None = Field(default=None, max_length=1000)


class PublicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    doi: str | None
    openalex_id: str | None
    title: str
    authors: list
    abstract: str | None
    publication_year: int | None
    journal: str | None
    url: str | None


class ReviewCreate(BaseModel):
    publication_id: int
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=10, max_length=10000)
    tags: list[str] = Field(default_factory=list, max_length=15)

    @field_validator("text", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class ReviewUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    text: str | None = Field(default=None, min_length=10, max_length=10000)
    tags: list[str] | None = Field(default=None, max_length=15)

    @field_validator("text", mode="before")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def reject_nulls(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно изменяемое поле")
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Значения не могут быть null")
        return self


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    publication_id: int
    user_id: int
    rating: int
    text: str
    sentiment: str | None
    sentiment_score: float | None
    sentiment_method: str | None = None
    status: str
    created_at: datetime
    tags: list[str] = []


class ModerationIn(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")
