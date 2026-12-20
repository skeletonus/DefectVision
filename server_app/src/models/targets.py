from typing import Annotated, Literal

from pydantic import BaseModel, Field


class image_size(BaseModel):
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class inference_result(BaseModel):
    image_size: image_size


class cls_result(inference_result):
    target_type: Literal["cls"] = "cls"
    targets: list[int]


class bbox_result(inference_result):
    target_type: Literal["bbox"] = "bbox"
    targets: dict[int, list[tuple[float, float, float, float]]]


class polygon_result(inference_result):
    target_type: Literal["polygon"] = "polygon"
    targets: dict[int, list[list[tuple[int, int]]]]


class rle_result(inference_result):
    target_type: Literal["rle"] = "rle"
    targets: dict[int, list[int]]


targets_result = Annotated[
    cls_result | bbox_result | polygon_result | rle_result,
    Field(discriminator="target_type"),
]
