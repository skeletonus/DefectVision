import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

import pandas as pd

from tools.validator import validator


class training_history:
    def __init__(self, config: dict | None = None):
        if config is not None:
            validator.validate_object(config, dict)

        self.config = config.copy() if config is not None else {}
        self.history = pd.DataFrame()
        self.summary = {}

    def add_epoch(self, epoch: int, values: dict):
        validator.validate_int(epoch, ge=1)
        validator.validate_object(values, dict)

        if "epoch" in values:
            raise ValueError("Epoch is a reserved key")

        if not self.history.empty:
            if epoch <= self.history["epoch"].iloc[-1]:
                raise ValueError("Epoch must be greater than previous epoch")

        row = pd.DataFrame([{"epoch": epoch, **values}])

        self.history = pd.concat(
            [self.history, row],
            ignore_index=True
        )

    def get_best_epoch(
        self,
        metric: str,
        mode: str = "min"
    ) -> dict:
        metric = validator.validate_str(
            metric, 
            valid_values=list(self.history.columns),
            must_change=False
        )
        mode = validator.validate_str(mode, ["min", "max"])

        values = self.history[metric].dropna()

        if values.empty:
            raise ValueError("Metric has no values")

        index = (
            values.idxmin() if mode == "min"
            else values.idxmax()
        )

        return self.history.loc[index].to_dict()

    def save(self, path: Path | str = "history.json"):
        path = validator.validate_file(
            path,
            must_exists=False,
            valid_formats=[".json"]
        )
        validator.validate_dir(
            path.parent,
            should_contain_smth=False
        )

        data = {
            "config": self.config,
            "history": json.loads(
                self.history.to_json(orient="records")
            ),
            "summary": self.summary
        }

        with path.open("w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4,
                allow_nan=False,
                default=str
            )

    @classmethod
    def load(cls, path: Path | str):
        path = validator.validate_file(
            path,
            valid_formats=[".json"]
        )

        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        validator.validate_object(data, dict)
        validator.validate_object(data["config"], dict)
        validator.validate_object(data["history"], list)
        validator.validate_object(data["summary"], dict)

        result = cls(config=data["config"])
        result.history = pd.DataFrame(data["history"])
        result.summary = data["summary"]

        return result

    def visualize(
        self,
        metrics: list[str],
        title: str = "Training history"
    ) -> Figure:
        validator.validate_object(metrics, list)
        validator.validate_object(title, str)

        if not metrics:
            raise ValueError("Metrics must not be empty")

        if self.history.empty:
            raise ValueError("Training history is empty")

        fig, ax = plt.subplots(figsize=(10, 5))

        for metric in metrics:
            metric = validator.validate_str(
                metric, 
                valid_values=list(self.history.columns),
                must_change=False
            )

            ax.plot(
                self.history["epoch"],
                self.history[metric],
                label=metric
            )

        ax.set_xlabel("Epoch")
        ax.set_ylabel("Value")
        ax.set_title(title)
        ax.legend()
        ax.grid(alpha=0.3)

        fig.tight_layout()

        return fig

    def generate_summary(
        self,
        monitor: str,
        mode: str = "min",
        stop_reason: str = "completed"
    ) -> dict:
        if self.history.empty:
            raise ValueError("Training history is empty")

        validator.validate_object(stop_reason, str)

        best_epoch = self.get_best_epoch(monitor, mode)

        self.summary = {
            "epochs_completed": len(self.history),
            "monitor": monitor,
            "mode": mode,
            "best_epoch": int(best_epoch["epoch"]),
            "best_score": float(best_epoch[monitor]),
            "stop_reason": stop_reason
        }

        if "duration" in self.history.columns:
            self.summary["total_duration"] = float(
                self.history["duration"].sum()
            )

        return self.summary