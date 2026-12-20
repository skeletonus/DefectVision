import { state } from './state.js';
import { updateSubmitButton } from './form.js';

const MAX_FILE_SIZE = 50 * 1024 * 1024;
const ALLOWED_TYPES = ['image/jpeg', 'image/png'];

// Возвращает сообщение об ошибке, если формат или размер файла не подходит.
function validateFile(file) {
    if (!ALLOWED_TYPES.includes(file.type)) {
        return 'Недопустимый формат файла';
    }

    if (file.size > MAX_FILE_SIZE) {
        return 'Размер файла превышает 50 МБ';
    }

    return null;
}

// Подключает обработчик выбора файла, проверяет его и сохраняет в состоянии.
export function initUpload() {
    const imageInput = document.querySelector('input[name="image"]');
    const status = document.querySelector('.inspection__status');
    const dropzone = document.querySelector('.upload__dropzone');

    // Проверяет и сохраняет выбранный файл.
    function handleFile(file) {
        state.selectedFile = null;

        if (!file) {
            status.textContent = 'Добавьте снимок';
        } else {
            const error = validateFile(file);

            if (error) {
                status.textContent = error;
                imageInput.value = '';
            } else {
                state.selectedFile = file;
                status.textContent = file.name;
            }
        }

        updateSubmitButton();
    }

    // Выбор файла через кнопку.
    imageInput.addEventListener('change', () => {
        handleFile(imageInput.files[0]);
    });

    // Перетаскивание файла над областью загрузки.
    dropzone.addEventListener('dragover', event => {
        event.preventDefault();
        dropzone.classList.add('upload__dropzone--active');
    });

    dropzone.addEventListener('dragleave', event => {
        if (!dropzone.contains(event.relatedTarget)) {
            dropzone.classList.remove('upload__dropzone--active');
        }
    });

    // Отпускание файла внутри области загрузки.
    dropzone.addEventListener('drop', event => {
        event.preventDefault();
        dropzone.classList.remove('upload__dropzone--active');

        imageInput.value = '';
        handleFile(event.dataTransfer.files[0]);
    });
}