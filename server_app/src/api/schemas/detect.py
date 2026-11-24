from pydantic import BaseModel, Field

from models.ModelInterface import Defect

class DetectResponse(BaseModel):
    defects: list[Defect]
    defect_names: dict[int, str]