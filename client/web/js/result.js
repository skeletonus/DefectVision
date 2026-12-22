import { inference_result } from './client_tools_js/index.js';

// Преобразует исходную фотографию в пиксели и накладывает разметку по ответу API.
export async function visualizeResult(file, response) {
    const bitmap = await createImageBitmap(file);

    const canvas = document.createElement('canvas');
    canvas.width = bitmap.width;
    canvas.height = bitmap.height;

    const ctx = canvas.getContext('2d');
    ctx.drawImage(bitmap, 0, 0);
    bitmap.close();

    const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);

    const result = new inference_result(pixels, response);

    return result.visualize();
}

// Выводит список обнаруженных типов дефектов и цвета из легенды.
export function renderDefects(legend) {
    const container = document.querySelector('.diagnosis__content');
    const count = document.querySelector('.diagnosis__count');

    const recommendation = document.querySelector('.diagnosis__recommendation');

    if (recommendation) recommendation.hidden = legend.size === 0;

    container.replaceChildren();
    count.textContent = `Типов: ${legend.size}`;

    document.querySelector('.result__legend').hidden = legend.size === 0;

    if (legend.size === 0) {
        container.textContent = 'Дефекты не обнаружены';
        return;
    }

    for (const [color, name] of legend) {
        const item = document.createElement('div');
        item.className = 'diagnosis__item';

        const marker = document.createElement('span');
        marker.className = 'diagnosis__marker';
        marker.style.backgroundColor =
            '#' + color.toString(16).padStart(6, '0');

        const title = document.createElement('h3');
        title.className = 'diagnosis__title';
        title.textContent = name;

        item.append(marker, title);
        container.append(item);
    }
}

// Временные адреса текущей пары изображений.
let originalImageUrl = null;
let markedImageUrl = null;

// Переключает изображение и оформление активной вкладки.
function showResultImage(view) {
    const url = view === 'original' ? originalImageUrl : markedImageUrl;
    if (!url) return;

    document.querySelector('.result__image').src = url;

    document.querySelectorAll('.result__tab').forEach(tab => {
        const active = tab.dataset.view === view;
        tab.classList.toggle('result__tab--active', active);
        tab.setAttribute('aria-pressed', String(active));
    });
}

// Подключает кнопки «Исходник» и «Разметка».
export function initResultTabs() {
    document.querySelectorAll('.result__tab').forEach(tab => {
        tab.addEventListener('click', () => showResultImage(tab.dataset.view));
    });
}

// Освобождает память, занятую адресами предыдущего результата.
function releaseImageUrls() {
    if (originalImageUrl) URL.revokeObjectURL(originalImageUrl);
    if (markedImageUrl) URL.revokeObjectURL(markedImageUrl);
}

// Создаёт разметку, обновляет изображение и список дефектов, показывает секцию.
export async function displayResult(file, response) {
    const [image, legend] = await visualizeResult(file, response);

    releaseImageUrls();
    originalImageUrl = URL.createObjectURL(file);
    markedImageUrl = URL.createObjectURL(image);

    const targetType = (response.result ?? response).target_type;
    const hasMarkup = targetType !== 'cls' && legend.size > 0;

    showResultImage(hasMarkup ? 'marked' : 'original');
    renderDefects(legend);

    document.querySelector('.result__tabs').hidden = !hasMarkup;
    document.querySelector('.result__legend').hidden = !hasMarkup;
    document.querySelector('.diagnosis__recommendation').hidden = !hasMarkup;

    const filename = document.querySelector('.result__filename');
    if (filename) filename.textContent = file.name;

    document.querySelector('.result__content').hidden = false;

    const caption = document.querySelector('.result__caption');
    if (caption) caption.hidden = false;
}
