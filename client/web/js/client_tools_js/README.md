# DefectVision API

API предназначено для получения категорий объектов и обнаружения дефектов на изображениях. Для обработки результатов предусмотрен пакет `client_tools`.

## 1. Получение категорий

**POST** `/categories`

Content-Type: `application/json`

### Тело запроса

```json
{
    "parentcategory_id": null
}
```

Если передать `null`, сервер вернёт категории верхнего уровня. Для получения дочерних категорий необходимо передать идентификатор родительской категории.

### Ответ сервера

```json
[
    {
        "id": 1,
        "name": "Metal",
        "has_children": true,
        "has_model": false
    },
    {
        "id": 2,
        "name": "Concrete",
        "has_children": false,
        "has_model": true
    }
]
```

| Поле | Описание |
| --- | --- |
| `id` | Идентификатор категории |
| `name` | Название категории |
| `has_children` | Наличие дочерних категорий |
| `has_model` | Наличие модели обнаружения дефектов |

Если `has_children` равно `true`, можно получить дочерние категории. Если `has_model` равно `true`, категорию можно использовать для обнаружения дефектов.

## 2. Обнаружение дефектов

**POST** `/detect`

Content-Type: `multipart/form-data`

### Параметры запроса

| Поле | Тип | Описание |
| --- | --- | --- |
| `category_id` | integer | Идентификатор выбранной категории |
| `image` | file | Изображение в формате JPEG или PNG |

### Ответ сервера

```json
{
    "image_size": {
        "width": 1600,
        "height": 256
    },
    "target_type": "rle",
    "targets": {
        "1": [
            1024,
            15,
            1280,
            20
        ],
        "3": [
            4096,
            32
        ]
    },
    "defect_names": {
        "1": "Scratch",
        "3": "Crack"
    }
}
```

| Поле | Описание |
| --- | --- |
| `image_size` | Размеры исходного изображения |
| `target_type` | Тип разметки |
| `targets` | Результаты обнаружения дефектов |
| `defect_names` | Соответствие идентификаторов классов названиям дефектов |

Поддерживаемые типы разметки:

| Тип | Описание |
| --- | --- |
| `cls` | Классификация |
| `bbox` | Ограничивающие рамки |
| `polygon` | Полигоны |
| `rle` | Маски в формате Run-Length Encoding |

Самостоятельно декодировать содержимое `targets` не требуется.

## 3. Использование в браузере

Пакет представляет собой ES-модули без внешних зависимостей. Разместите каталог `client_tools_js` в веб-приложении и импортируйте `index.js`. Используйте HTTP-сервер, а не `file://`.

```javascript
import { inference_result } from './client_tools_js/index.js';

// file – File из input[type=file], categoryId – выбранная категория.
// api – базовый URL сервера (или пустая строка при общем origin).
const form = new FormData();
form.append('category_id', String(categoryId));
form.append('image', file);
const res = await fetch(`${api}/detect`, {method: 'POST', body: form});
if (!res.ok) throw new Error(await res.text());
const response = await res.json();

const bitmap = await createImageBitmap(file);
const canvas = document.createElement('canvas');
canvas.width = bitmap.width;
canvas.height = bitmap.height;
const ctx = canvas.getContext('2d');
ctx.drawImage(bitmap, 0, 0);
bitmap.close();
const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
const result = new inference_result(pixels, response);
const [image, legend] = await result.visualize();
```

`image` – PNG Blob, `legend` – Map<number, string>, ключи в формате 0xRRGGBB. Для отображения Blob в HTML используйте `URL.createObjectURL(image)` как `src` элемента img. Освобождайте предыдущий URL через `URL.revokeObjectURL()` после замены или удаления изображения.

```javascript
for (const [color, name] of legend) {
    const cssColor = '#' + color.toString(16).padStart(6, '0');
    console.log(cssColor, name);
}
```

Изображение должно иметь исходные размеры и ориентацию, соответствующие серверной разметке. Для запросов к другому origin сервер должен разрешать CORS. Не задавайте Content-Type для FormData вручную.

## 4. Дополнительные возможности

```javascript
const [selectedImage, selectedLegend] = await result.visualize([1]);
const masks = result.get_masks(); // Map<number, mask>
const fullLegend = result.get_legend();
```

Маска содержит width, height и pixels (Uint8Array, построчный порядок, 0 или 1). Маски создаются один раз и возвращаются без копирования. Не изменяйте их, если не хотите менять результат визуализации. `visualize([])` возвращает изображение без разметки. Для cls пространственные маски отсутствуют, но легенда содержит обнаруженные классы. При отсутствии дефектов легенда пуста. Цвета сохраняются при переключении классов. Дополнительные аргументы конструктора – alpha (по умолчанию 0.5, диапазон 0–1) и thickness (2 пикселя, положительное число).

Поддерживаются плоский ответ актуальной схемы server_api_updated.zip и ранее согласованный вложенный формат с полем result. RLE декодируется из 1-based column-major в построчную маску; bbox использует исключающие правую и нижнюю границы. Контуры bbox и polygon растеризуются Canvas API, поэтому могут отличаться от OpenCV. Входной ImageData копируется; PNG сохраняет размеры, но не исходные метаданные файла. При более чем 180 классах возможны совпадения цветов.

## 5. Проверка

`npm test` запускает тесты Node.js для RLE, смешивания цветов, классификации, пустого результата и координат bbox. Canvas и PNG-кодирование требуют браузера и не проверены этими тестами. Серверные запросы не запускались.
