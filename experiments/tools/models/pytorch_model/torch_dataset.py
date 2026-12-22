from typing import Callable
from torch.utils.data import Dataset

from ...dataset.dataset import dataset
from ...validator import validator


class torch_dataset(Dataset):
    def __init__(
        self,
        ds: dataset,
        transform: Callable
    ):
        validator.validate_object(ds, dataset)

        if not callable(transform):
            raise TypeError("Transform must be callable")

        self.ds = ds
        self.transform = transform

    def __len__(self) -> int:
        return len(self.ds.targets_df)

    def __getitem__(self, index: int):
        validator.validate_int(
            index,
            ge=0,
            le=len(self) - 1
        )

        row = self.ds.targets_df.iloc[index]

        pixels = row["image"].load(self.ds.images_dir)
        target = row["targets"]


        return self.transform(pixels, target)