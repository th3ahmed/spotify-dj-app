from pydantic import BaseModel


class CategoryCreate(BaseModel):
    name: str
    parent_id: int | None = None
    icon: str | None = None


class CategoryUpdate(BaseModel):
    name: str | None = None
    parent_id: int | None = None
    icon: str | None = None


class CategoryOut(BaseModel):
    id: int
    name: str
    parent_id: int | None
    icon: str | None
    is_system: bool

    class Config:
        from_attributes = True
