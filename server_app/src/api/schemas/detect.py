from pydantic import BaseModel

from ...models.targets import targets_result


class detect_response(BaseModel):
    result: targets_result
    defect_names: dict[int, str]