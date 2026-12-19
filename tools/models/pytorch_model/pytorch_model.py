import math
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from typing import Callable

import torch
from torch import nn
from torch.optim import Optimizer
from torch.optim.lr_scheduler import LRScheduler, ReduceLROnPlateau
from torch.utils.data import DataLoader
from torchmetrics import Metric
from tqdm.auto import tqdm

from ..interfaces.model_interface import model_interface
from ..interfaces.trainable_model_interface import trainable_model_interface
from ..interfaces.exportable_model_interface import exportable_model_interface
from ..training_history import training_history

from ...validator import validator


WEIGHTS_FORMATS = [".pt", ".pth"]

ONNX = "onnx"
PT2 = "pt2"

EXPORT_FORMATS = [ONNX, PT2]


class torch_model(
    model_interface,
    trainable_model_interface,
    exportable_model_interface
):
    def __init__(
        self,
        model: nn.Module,
        preprocess_fn: Callable,
        postprocess_fn: Callable,
        device: str | torch.device = "cpu"
    ):
        validator.validate_object(model, nn.Module)
        validator.validate_object(device, (str, torch.device))

        if not callable(preprocess_fn):
            raise TypeError("Preprocess function must be callable")

        if not callable(postprocess_fn):
            raise TypeError("Postprocess function must be callable")

        self.device = torch.device(device)
        self.model = model.to(self.device)

        self.preprocess_fn = preprocess_fn
        self.postprocess_fn = postprocess_fn

# Методы, не связанные с предсказанием

    def to(self, device: str | torch.device):
        validator.validate_object(device, (str, torch.device))

        device = torch.device(device)
        self.model.to(device)
        self.device = device

    def to_device(self, data):
            if isinstance(data, torch.Tensor):
                return data.to(self.device,  non_blocking=True)

            if isinstance(data, list):
                return [self.to_device(item) for item in data]

            if isinstance(data, tuple):
                return tuple(self.to_device(item) for item in data)

            if isinstance(data, dict):
                return {
                    key: self.to_device(value)
                    for key, value in data.items()
                }

            return data
    
    def load_weights(self, path: Path | str):
        path = validator.validate_file(path, valid_formats=WEIGHTS_FORMATS)

        state_dict = torch.load(
            path,
            map_location=self.device,
            weights_only=True
        )

        validator.validate_object(state_dict, dict)

        self.model.load_state_dict(state_dict)

    def save_weights(
            self, 
            path: Path | str = None,
        ):
        if path is None:
            path = Path('model.pth')
        else:
            path = validator.validate_file(path, must_exists=False, valid_formats=WEIGHTS_FORMATS)

        torch.save(self.model.state_dict(), path)

    def export(
        self,
        path: Path | str,
        model_format: str,
        example_inputs: tuple,
        **kwargs
    ):
        model_format = validator.validate_str(
            model_format,
            EXPORT_FORMATS
        )

        path = validator.validate_file(
            path,
            must_exists=False,
            valid_formats=[f".{model_format}"]
        )

        validator.validate_dir(
            path.parent,
            should_contain_smth=False
        )

        validator.validate_object(example_inputs, tuple)

        example_inputs = self.to_device(example_inputs)

        self.model.eval()

        if model_format == ONNX:
            torch.onnx.export(
                self.model,
                example_inputs,
                str(path),
                **kwargs
            )

        elif model_format == PT2:
            exported_model = torch.export.export(
                self.model,
                example_inputs,
                **kwargs
            )

            torch.export.save(exported_model, path)

    def get_parameters_count(self) -> int:
        return sum(
            p.numel()
            for p in self.model.parameters()
        )

    def get_trainable_parameters_count(self) -> int:
        return sum(
            p.numel()
            for p in self.model.parameters()
            if p.requires_grad
        )

# Методы, связанные с предсказанием
  
    def preprocess(self, inputs):
        return self.preprocess_fn(inputs)

    def predict(self, inputs):
        self.model.eval()

        with torch.inference_mode():
            return self.model(self.to_device(inputs))

    def postprocess(self, outputs):
        return self.postprocess_fn(outputs)

    def evaluate(
        self,
        dataloader: DataLoader,
        metrics: dict[str, Metric],
        evaluation_step_fn: Callable
    ) -> dict:
        validator.validate_object(dataloader, DataLoader)
        validator.validate_object(metrics, dict)

        if not callable(evaluation_step_fn):
            raise TypeError("Evaluation step must be callable")

        if not metrics:
            raise ValueError("Metrics must not be empty")

        for name, metric in metrics.items():
            validator.validate_object(name, str)
            validator.validate_object(metric, Metric)

        for metric in metrics.values():
            metric.to(self.device)
            metric.reset()

        self.model.eval()

        with torch.no_grad():
            for batch in dataloader:
                batch = self.to_device(batch)

                predictions, targets = evaluation_step_fn(
                    self.predict,
                    batch
                )

                for metric in metrics.values():
                    metric.update(predictions, targets)

            results = {
                name: metric.compute()
                for name, metric in metrics.items()
            }

        return results

# Обучение

    def _validate_train_params(
        self,
        dataloader: DataLoader,
        optimizer: Optimizer,
        epochs: int,
        training_step_fn: Callable,
        val_dataloader: DataLoader | None,
        validation_step_fn: Callable | None,
        metrics: dict[str, Metric] | None,
        scheduler: LRScheduler | ReduceLROnPlateau | None,
        scheduler_step: str,
        monitor: str | None,
        mode: str,
        patience: int | None,
        min_delta: float,
        restore_best_weights: bool,
        max_grad_norm: float | None,
        accumulation_steps: int,
        amp: bool,
        checkpoint_path: Path | str | None,
        checkpoint_interval: int,
    ) -> tuple[str, str, str, dict[str, Metric] | None]:

        # Основные параметры
        validator.validate_object(dataloader, DataLoader)
        validator.validate_object(optimizer, Optimizer)
        validator.validate_int(epochs, ge=1)
        validator.validate_callable(training_step_fn)

        if len(dataloader) == 0:
            raise ValueError("Training dataloader is empty")

        # Параметры модели и оптимизатора
        model_params = {
            id(param)
            for param in self.model.parameters()
        }

        trainable_params = {
            id(param)
            for param in self.model.parameters()
            if param.requires_grad
        }

        optimizer_params = {
            id(param)
            for group in optimizer.param_groups
            for param in group["params"]
        }

        if not trainable_params:
            raise ValueError("Model has no trainable parameters")

        if not optimizer_params.issubset(model_params):
            raise ValueError("Optimizer contains parameters outside the model")

        if not trainable_params.issubset(optimizer_params):
            raise ValueError("Optimizer does not contain all trainable parameters")

        # Валидационная выборка
        if val_dataloader is not None:
            validator.validate_object(val_dataloader, DataLoader)
            validator.validate_callable(validation_step_fn)

            if len(val_dataloader) == 0:
                raise ValueError("Validation dataloader is empty")

        elif validation_step_fn is not None or metrics is not None:
            raise ValueError("Validation dataloader is required")

        # Метрики
        if metrics is not None:
            validator.validate_object(metrics, dict)

            if not metrics:
                raise ValueError("Metrics must not be empty")

            unique_metrics = {}
            metric_ids = set()

            for name, metric in metrics.items():
                validator.validate_object(name, str)
                validator.validate_object(metric, Metric)

                metric_id = id(metric)

                if metric_id not in metric_ids:
                    unique_metrics[name] = metric
                    metric_ids.add(metric_id)

            metrics = unique_metrics

        # Отслеживаемый показатель
        if monitor is None:
            monitor = "val_loss" if val_dataloader is not None else "train_loss"
        else:
            available_monitors = ["train_loss"]

            if val_dataloader is not None:
                available_monitors.append("val_loss")

            if metrics is not None:
                available_monitors.extend(f"val_{name}" for name in metrics)

            validator.validate_object(monitor, str)

            if monitor not in available_monitors:
                raise ValueError(f"Unknown monitor: {monitor}")

        mode = validator.validate_str(mode, ["min", "max"])

        # Early Stopping
        if patience is not None:
            validator.validate_int(patience, ge=1)

        validator.validate_float(min_delta, ge=0.0)
        validator.validate_object(restore_best_weights, bool)

        # Gradient Clipping
        if max_grad_norm is not None:
            validator.validate_float(max_grad_norm, ge=0.0)

            if max_grad_norm == 0:
                raise ValueError("Max gradient norm must be positive")

        # Gradient Accumulation
        validator.validate_int(accumulation_steps, ge=1)

        # Learning Rate Scheduler
        scheduler_step = validator.validate_str(scheduler_step, ["batch", "epoch"])

        if scheduler is not None:
            validator.validate_object(scheduler, (LRScheduler, ReduceLROnPlateau))

            if scheduler.optimizer is not optimizer:
                raise ValueError("Scheduler optimizer mismatch")

            if isinstance(scheduler, ReduceLROnPlateau):
                if scheduler_step != "epoch":
                    raise ValueError("ReduceLROnPlateau requires epoch scheduling")

                if scheduler.mode != mode:
                    raise ValueError("Scheduler mode must match monitor mode")

            if isinstance(
                scheduler, (
                    torch.optim.lr_scheduler.OneCycleLR,
                    torch.optim.lr_scheduler.CyclicLR
                )
            ):
                if scheduler_step != "batch":
                    raise ValueError("Scheduler requires batch scheduling")

            if isinstance(scheduler, torch.optim.lr_scheduler.OneCycleLR):
                total_steps = epochs * math.ceil(len(dataloader) / accumulation_steps)

                if scheduler.last_epoch + total_steps > scheduler.total_steps:
                    raise ValueError("OneCycleLR has insufficient remaining steps")

        # Automatic Mixed Precision
        validator.validate_object(amp, bool)

        if amp:
            if self.device.type != "cuda":
                raise ValueError("AMP requires CUDA in this implementation")

            if not torch.cuda.is_available():
                raise ValueError("CUDA is not available")

        # Checkpoints
        if checkpoint_path is not None:
            validator.validate_file(
                checkpoint_path,
                valid_formats=WEIGHTS_FORMATS,
                must_exists=False
            )

            validator.validate_int(checkpoint_interval, ge=1)

        return scheduler_step, monitor, mode, metrics



    def _validate_loss(
        self,
        loss: torch.Tensor,
        requires_grad: bool = False
    ) -> float:
        validator.validate_object(loss, torch.Tensor)

        if loss.ndim != 0:
            raise ValueError("Loss must be a scalar")

        if not loss.is_floating_point():
            raise TypeError("Loss must be floating point")

        if requires_grad and not loss.requires_grad:
            raise ValueError("Loss must require gradients")

        value = loss.detach().item()

        if not math.isfinite(value):
            raise ValueError("Loss must be finite")

        return value

    def _validate_metric_value(self, value) -> float:
        if isinstance(value, torch.Tensor):
            if value.numel() != 1:
                raise ValueError("Metric must contain a single value")

            value = value.detach().item()

        validator.validate_object(value, (int, float))

        value = float(value)

        if not math.isfinite(value):
            raise ValueError("Metric value must be finite")

        return value

    def _train_one_batch(
        self,
        batch,
        batch_index: int,
        batches_count: int,
        optimizer: Optimizer,
        training_step_fn: Callable,
        scaler: torch.amp.GradScaler,
        amp: bool,
        accumulation_steps: int,
        max_grad_norm: float | None,
        scheduler: LRScheduler | None,
        scheduler_step: str
    ) -> float:

        # Перенос данных на устройство
        batch = self.to_device(batch)

        # Определение размера группы накопления градиентов
        group_start = (batch_index // accumulation_steps) * accumulation_steps
        group_size = min(
            accumulation_steps,
            batches_count - group_start
        )

        # Прямой проход и вычисление функции потерь
        with torch.autocast(device_type=self.device.type, enabled=amp):
            loss = training_step_fn(self.model, batch)

        loss_value = self._validate_loss(loss, requires_grad=True)

        # Обратное распространение ошибки
        scaler.scale(loss / group_size).backward()

        # Определение необходимости обновления весов
        should_update = (
            (batch_index + 1) % accumulation_steps == 0
            or batch_index + 1 == batches_count
        )

        if should_update:

            # Ограничение нормы градиентов
            if max_grad_norm is not None:
                scaler.unscale_(optimizer)

                torch.nn.utils.clip_grad_norm_(
                    self.model.parameters(),
                    max_norm=max_grad_norm
                )

            # Обновление весов модели
            previous_scale = scaler.get_scale()

            scaler.step(optimizer)
            scaler.update()

            optimizer_updated = scaler.get_scale() >= previous_scale

            # Обнуление накопленных градиентов
            optimizer.zero_grad(set_to_none=True)

            # Обновление расписания скорости обучения
            if (
                scheduler is not None
                and scheduler_step == "batch"
                and optimizer_updated
            ):
                scheduler.step()

        return loss_value

    def _validate_one_epoch(
        self,
        dataloader: DataLoader,
        validation_step_fn: Callable,
        metrics: dict[str, Metric] | None
    ) -> dict:

        self.model.eval()

        # Подготовка метрик
        if metrics is not None:
            for metric in metrics.values():
                metric.to(self.device)
                metric.reset()

        val_loss = 0.0
        values = {}

        # Проход по валидационной выборке
        with torch.inference_mode():
            for batch in dataloader:
                batch = self.to_device(batch)

                loss, predictions, targets = validation_step_fn(
                    self.predict,
                    batch
                )

                # Накопление ошибки
                val_loss += self._validate_loss(loss)

                # Обновление метрик
                if metrics is not None:
                    for metric in metrics.values():
                        metric.update(predictions, targets)

            # Вычисление итоговых показателей
            values["val_loss"] = val_loss / len(dataloader)

            if metrics is not None:
                for name, metric in metrics.items():
                    values[f"val_{name}"] = self._validate_metric_value(
                        metric.compute()
                    )

        return values
        
    def _train_one_epoch(
        self,
        epoch: int,
        epochs: int,
        dataloader: DataLoader,
        optimizer: Optimizer,
        training_step_fn: Callable,
        val_dataloader: DataLoader | None,
        validation_step_fn: Callable | None,
        metrics: dict[str, Metric] | None,
        scheduler: LRScheduler | None,
        scheduler_step: str,
        monitor: str,
        mode: str,
        patience: int | None,
        min_delta: float,
        restore_best_weights: bool,
        max_grad_norm: float | None,
        accumulation_steps: int,
        amp: bool,
        scaler: torch.amp.GradScaler,
        history: training_history,
        state: dict,
        checkpoint_path: Path | str | None,
        checkpoint_interval: int,
    ) -> bool:

        # Подготовка к обучению за эпоху
        start = perf_counter()

        self.model.train()
        optimizer.zero_grad(set_to_none=True)

        train_loss = 0.0
        batches_count = len(dataloader)

        # Фиксация скорости обучения
        values = {
            f"lr_{i}": float(group["lr"])
            for i, group in enumerate(optimizer.param_groups)
        }

        progress = tqdm(dataloader, desc=f"Epoch {epoch}/{epochs}")

        # Цикл обучения по батчам
        for batch_index, batch in enumerate(progress):
            train_loss += self._train_one_batch(
                batch=batch,
                batch_index=batch_index,
                batches_count=batches_count,
                optimizer=optimizer,
                training_step_fn=training_step_fn,
                scaler=scaler,
                amp=amp,
                accumulation_steps=accumulation_steps,
                max_grad_norm=max_grad_norm,
                scheduler=scheduler,
                scheduler_step=scheduler_step
            )

            progress.set_postfix(loss=train_loss / (batch_index + 1))

        values["train_loss"] = train_loss / batches_count

        # Валидация модели
        if val_dataloader is not None:
            values.update(
                self._validate_one_epoch(
                    val_dataloader,
                    validation_step_fn,
                    metrics
                )
            )
        # Получение отслеживаемого показателя
        score = values[monitor]

        # Обновление расписания скорости обучения
        if scheduler is not None and scheduler_step == "epoch":
            if isinstance(scheduler, ReduceLROnPlateau):
                scheduler.step(score)
            else:
                scheduler.step()

        # Сохранение лучшего состояния модели
        is_best = (
            score < state["best_score"]
            if mode == "min"
            else score > state["best_score"]
        )

        if is_best:
            state["best_score"] = score

            if restore_best_weights or checkpoint_path is not None:
                state["best_weights"] = deepcopy(
                    self.model.state_dict()
                )

        # Проверка значительного улучшения
        improved = (
            score < state["stopping_score"] - min_delta
            if mode == "min"
            else score > state["stopping_score"] + min_delta
        )

        if improved:
            state["stopping_score"] = score
            state["epochs_without_improvement"] = 0
        else:
            state["epochs_without_improvement"] += 1

        # Сохранение результатов эпохи
        values["duration"] = perf_counter() - start
        history.add_epoch(epoch, values)

        print(f"Epoch {epoch}/{epochs}: {monitor}={score:.6f}")

        # Чекпоинт весов
        if (
            checkpoint_path is not None
            and epoch % checkpoint_interval == 0
            and state["best_weights"] is not None
        ):
            torch.save(state["best_weights"], checkpoint_path)

        # Проверка условия ранней остановки
        if (
            patience is not None
            and state["epochs_without_improvement"] >= patience
        ):
            state["stop_reason"] = "early_stopping"
            print(f"Early stopping at epoch {epoch}")
            return True

        return False
    
    def train(
        self,
        dataloader: DataLoader,
        optimizer: Optimizer,
        epochs: int,
        training_step_fn: Callable,
        *,
        val_dataloader: DataLoader | None = None,
        validation_step_fn: Callable | None = None,
        metrics: dict[str, Metric] | None = None,
        scheduler: LRScheduler | ReduceLROnPlateau | None = None,
        scheduler_step: str = "epoch",
        monitor: str | None = None,
        mode: str = "min",
        patience: int | None = None,
        min_delta: float = 0.0,
        restore_best_weights: bool = True,
        max_grad_norm: float | None = None,
        accumulation_steps: int = 1,
        amp: bool = False,
        checkpoint_path: Path | str | None = None,
        checkpoint_interval: int = 1,
    ) -> training_history:
        
        scheduler_step, monitor, mode, metrics = self._validate_train_params(
            **{k: v for k, v in locals().items() if k != "self"}
        )

    # Подготовка к обучению модели

        # Инициализация смешанной точности
        scaler = torch.amp.GradScaler(self.device.type,enabled=amp)

        # Сохранение конфигурации обучения
        history = training_history(config={
            "model": type(self.model).__name__,
            "device": str(self.device),
            "epochs": epochs,
            "batch_size": dataloader.batch_size,
            "optimizer": type(optimizer).__name__,
            "optimizer_defaults": optimizer.defaults.copy(),
            "scheduler": type(scheduler).__name__ if scheduler is not None else None,
            "scheduler_step": scheduler_step,
            "monitor": monitor,
            "mode": mode,
            "patience": patience,
            "min_delta": min_delta,
            "restore_best_weights": restore_best_weights,
            "max_grad_norm": max_grad_norm,
            "accumulation_steps": accumulation_steps,
            "amp": amp,
            "metrics": list(metrics) if metrics is not None else []
        })

        # Состояние процесса обучения
        state = {
            "best_score": float("inf") if mode == "min" else -float("inf"),
            "stopping_score": float("inf") if mode == "min" else -float("inf"),
            "best_weights": None,
            "epochs_without_improvement": 0,
            "stop_reason": "completed"
        }

    # Цикл обучения по эпохам

        for epoch in range(1, epochs + 1):
            should_stop = self._train_one_epoch(
                epoch=epoch,
                epochs=epochs,
                dataloader=dataloader,
                optimizer=optimizer,
                training_step_fn=training_step_fn,
                val_dataloader=val_dataloader,
                validation_step_fn=validation_step_fn,
                metrics=metrics,
                scheduler=scheduler,
                scheduler_step=scheduler_step,
                monitor=monitor,
                mode=mode,
                patience=patience,
                min_delta=min_delta,
                restore_best_weights=restore_best_weights,
                max_grad_norm=max_grad_norm,
                accumulation_steps=accumulation_steps,
                amp=amp,
                scaler=scaler,
                history=history,
                state=state,
                checkpoint_path=checkpoint_path,
                checkpoint_interval=checkpoint_interval
            )

            if should_stop:
                break

        # Сохранение по чекпоинтам
        if checkpoint_path is not None and state["best_weights"] is not None:
            torch.save(state["best_weights"], checkpoint_path)
    
        # Восстановление лучших весов
        if restore_best_weights and state["best_weights"] is not None:
            self.model.load_state_dict(state["best_weights"])

        # Завершение обучения
        self.model.eval()

        history.generate_summary(
            monitor=monitor,
            mode=mode,
            stop_reason=state["stop_reason"]
        )

        return history