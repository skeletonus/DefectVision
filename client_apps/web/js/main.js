import { getCategories, detectDefects } from './api.js';
import { initCategories } from './categories.js';
import { initUpload } from './upload.js';
import { initForm } from './form.js';
import { initResultTabs } from './result.js';

// Подключает обработчики интерфейса и загружает начальные категории.
async function init() {
    initForm(detectDefects);
    initUpload();
    initResultTabs();
    await initCategories(getCategories);
}

await init();
