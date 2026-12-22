import { state } from './state.js';
import { displayResult } from './result.js';

// Разрешает отправку, только если есть файл и категория с моделью.
export function updateSubmitButton() {
    const submitButton = document.querySelector('.inspection__submit');

    submitButton.disabled = !(
        state.selectedFile &&
        state.selectedCategory &&
        !state.isAnalyzing
    );
}

// Подключает отправку формы и задаёт начальное состояние кнопки.
export function initForm(detectDefects) {
    const form = document.querySelector('.inspection__form');

    form.addEventListener('submit', (event) => {
        handleSubmit(event, detectDefects);
    });

    updateSubmitButton();
}

// Отправляет выбранные данные на анализ и передаёт ответ в модуль результата.
async function handleSubmit(event, detectDefects) {
    event.preventDefault();

    const { selectedFile, selectedCategory, isAnalyzing } = state;
    if (!selectedFile || !selectedCategory || isAnalyzing) return;

    state.isAnalyzing = true;
    updateSubmitButton();

    try {
        const response = await detectDefects(selectedCategory.id, selectedFile);
        await displayResult(selectedFile, response);
    } catch (error) {
        document.querySelector('.inspection__status').textContent =
            error.message === 'Image size mismatch'
                ? 'Размер изображения не совпадает с разметкой сервера'
                : 'Ошибка анализа изображения';

        console.error(error);
    } finally {
        state.isAnalyzing = false;
        updateSubmitButton();
    }
}
