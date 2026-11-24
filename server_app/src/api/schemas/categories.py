from pydantic import BaseModel, Field, RootModel

class CategoriesRequest(BaseModel):
    parentcategory_id: int | None = Field(ge = 1)

class CategoriesResponse(RootModel[dict[int, str]]):
    pass