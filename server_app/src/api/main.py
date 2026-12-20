from pathlib import Path
import os

from fastapi import (
    FastAPI,
    Form, File, UploadFile, 
    HTTPException, status
)
from fastapi.middleware.cors import CORSMiddleware

from contextlib import asynccontextmanager
import asyncio

from ..managers.config_manager import config_manager
from ..managers.database_manager import database_manager
from ..managers.model_manager import model_manager
from ..managers.inference_scheduler import inference_scheduler

from .request_validator import request_validator
from .schemas.categories import categories_request, categories_response
from .schemas.detect import detect_response

# пути к конфигам
config_dir = Path(__file__).resolve().parents[2] / 'configs'

default_config_path = config_dir / 'default.yaml'
local_config_path = config_dir / 'local.yaml'

# объект менеджера конфигов
cm = config_manager(
    default_path=default_config_path,
    local_path=local_config_path
)

# объекты менеджеров
dm = cm.create_object_by_config(
    cls=database_manager,
    default=cm.default['database_manager'],
    local=cm.local.get('database_manager', {})
)
mm = cm.create_object_by_config(
    cls=model_manager,
    default=cm.default['model_manager'],
    local=cm.local.get('model_manager', {}),
    database_manager=dm
)
ins = cm.create_object_by_config(
    cls=inference_scheduler,
    default=cm.default['inference_scheduler'],
    local=cm.local.get('inference_scheduler', {}),
    model_manager=mm
)
# валидатор
rv = cm.create_object_by_config(
    cls=request_validator,
    default=cm.default['request_validator'],
    local=cm.local.get('request_validator', {}),
    database_manager=dm
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """
    Описывает работу приложения:
        До работы: создание фоновых процессов-воркеров
        Во время работы: прием запросов
        После работы: остановка воркеров
    """
    # подключаемся к БД
    await dm.connect()

    workers = []

    try:
        # запускаем воркеры
        workers.append(
             asyncio.create_task(ins._worker())
        )
        workers.append(
            asyncio.create_task(mm._worker())
        )

        yield
    finally:
        try:
            # завершаем воркеры
            for worker in workers:
                worker.cancel()

            # дожидаемся завершения воркеров
            await asyncio.gather(
                *workers,
                return_exceptions=True
            )

            # завершаем задачи
            ins.cancel_tasks()
        finally:
            # разрываем соедиенеие с БД
            await dm.disconnect()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ["CORS_ORIGINS"].split(","),
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)

@app.post("/detect", response_model=detect_response)
async def detect(
    category_id: int = Form(ge=1),
    image: UploadFile = File()
):
    """
    Определяет тип и расположение дефектов по фото
    """

    try:
        await rv.validate_category_exists(category_id)
        await rv.validate_model_by_category_exists(category_id)
    except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=str(e)
            )

    try:
        image = await rv.validate_perform_image(image)
    except ValueError as e:
         raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, 
                    detail=str(e)
                )
    try:
        result, defect_names = await ins.add_task(
            category_id, image
        )
    except asyncio.QueueFull:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Inference queue is full"
        )

    return detect_response(
        result=result,
        defect_names={
            defect_id: defect_names[defect_id]
            for defect_id in result.targets
        }
    )

    
@app.post("/categories", response_model = categories_response)
async def get_categories_child(request: categories_request):
    """
    Возвращает дочерние категории переданной категории
    """
    parent_category_id = request.parent_category_id

    if parent_category_id is not None:
        try:
            await rv.validate_category_exists(parent_category_id)
        except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, 
                    detail=str(e)
                )

    categories = await dm.get_categories_by_parent(parent_category_id)

    return categories_response(categories)
