from pathlib import Path

from fastapi import (
    FastAPI,
    Form, File, UploadFile, 
    HTTPException, status
)

from contextlib import asynccontextmanager
import asyncio

from managers.ConfigManager import ConfigManager
from managers.DatabaseManager import DatabaseManager
from managers.ModelManager import ModelManager
from managers.InferenceScheduler import InferenceScheduler

from api.RequestValidator import RequestValidator

from api.schemas.categories import (
    CategoriesRequest,
    CategoriesResponse
)

from api.schemas.detect import (
    DetectResponse
)

# пути к конфигам
config_dir = Path(__file__).resolve().parents[2] / 'configs'

default_config_path = config_dir / 'default.yaml'
local_config_path = config_dir / 'local.yaml'

# объект менеджера конфигов
cm = ConfigManager(
    default_path=default_config_path,
    local_path=local_config_path
)

# объекты менеджеров
database_manager = cm.create_object_by_config(
    cls=DatabaseManager,
    default=cm.default['database_manager'],
    local=cm.local['database_manager']
)
model_manager = cm.create_object_by_config(
    cls=ModelManager,
    default=cm.default['model_manager'],
    local=cm.local['model_manager'],
    database_manager=database_manager
)
inference_scheduler = cm.create_object_by_config(
    cls=InferenceScheduler,
    default=cm.default['inference_scheduler'],
    local=cm.local['inference_scheduler'],
    model_manager=model_manager
)
# валидатор
request_validator = cm.create_object_by_config(
    cls=RequestValidator,
    default=cm.default['request_validator'],
    local=cm.local['request_validator'],
    database_manager=database_manager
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
    await database_manager.connect()

    workers = []

    try:
        # запускаем воркеры
        workers.append(
             asyncio.create_task(inference_scheduler._worker())
        )
        workers.append(
            asyncio.create_task(model_manager._worker())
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
            inference_scheduler.cancel_tasks()
        finally:
            # разрываем соедиенеие с БД
            await database_manager.disconnect()

app = FastAPI(lifespan=lifespan)

@app.post("/detect", response_model=DetectResponse)
async def detect(
    category_id: int = Form(ge=1),
    image: UploadFile = File()
):
    """
    Определяет тип и расположение дефектов по фото
    """

    try:
        await request_validator.validate_category_exists(category_id)
        await request_validator.validate_model_by_category_exists(category_id)
    except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=str(e)
            )

    try:
        image = await request_validator.validate_perform_image(image)
    except ValueError as e:
         raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, 
                    detail=str(e)
                )
    try: 
        defects = await inference_scheduler.add_task(category_id, image)
    except asyncio.QueueFull:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Inference queue is full"
        )

    defects_id = [defect.defect_id for defect in defects]

    defect_names = await database_manager.get_defect_names_by_id(defects_id)

    return DetectResponse(
        defects=defects, 
        defect_names=defect_names
    )

    
@app.post("/categories", response_model = CategoriesResponse)
async def get_categories_child(request: CategoriesRequest):
    """
    Возвращает дочерние категории переданной категории
    """
    parent_category_id = request.parentcategory_id

    if parent_category_id is not None:
        try:
            await request_validator.validate_category_exists(parent_category_id)
        except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, 
                    detail=str(e)
                )

    categories = await database_manager.get_categories_by_parent(parent_category_id)

    return CategoriesResponse(categories)
