from pydantic import BaseModel, Field, RootModel


class categories_request(BaseModel):
    parent_category_id: int | None = Field(ge=1)


class category(BaseModel):
    id: int = Field(ge=1)
    name: str
    has_children: bool
    has_model: bool


class categories_response(RootModel[list[category]]):
    pass