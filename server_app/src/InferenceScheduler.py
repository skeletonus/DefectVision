from PIL import Image
import asyncio
from dataclasses import dataclass

from ModelManager import ModelManager

@dataclass
class InferenceTask:
    category_id: int
    image: Image.Image
    future: asyncio.Future

class InferenceScheduler:
    MAX_REQUESTS = 20

    def __init__(self, model_manager: ModelManager):
        self._queue = asyncio.Queue(maxsize=self.MAX_REQUESTS)
        self.model_manager = model_manager

    async def add_task(self, category_id: int, image: Image.Image):
        """
        Добавляет задачу инференса в очередь
        """
        # результат инференса будет записан в future
        future = asyncio.get_running_loop().create_future() 
        # добавляем задачу в очередь
        self._queue.put_nowait(InferenceTask(category_id=category_id, image=image, future=future))

        # ждем заполнения future результатом инференса и возвращаем его
        return await future

    async def _worker(self):
        """
        Выполняет задачи из очереди
        """
        while True:
            # достаем задачу из очереди
            task = await self._queue.get()
            model_acquired = False
            try:
                if task.future.cancelled():
                    # если future был отменен, пропускаем задачу
                    continue

                # достаем модель по category_id из менеджера моделей
                model = await self.model_manager.get_model(task.category_id)
                model_acquired = True

                if task.future.cancelled():
                    # если future был отменен, пропускаем задачу
                    continue
                
                # выполняем инференс в отдельном потоке, чтобы не блокировать event loop
                result = await asyncio.to_thread(model.run, task.image)

                if not task.future.done():
                    # записываем результат инференса в future
                    task.future.set_result(result)

            except Exception as e:
                if not task.future.done():
                    # если произошла ошибка, записываем ее в future
                    task.future.set_exception(e)
            finally:
                try:
                    # если модель была успешно получена, устанавливаем ее неактивной
                    if model_acquired:
                        self.model_manager.set_model_not_active(task.category_id)
                finally:
                    # отмечаем задачу как выполненную в очереди
                    self._queue.task_done()

