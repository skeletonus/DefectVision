import { state } from './state.js';
import { updateSubmitButton } from './form.js';

// Управляет деревом категорий, используя getCategories из выбранного API.
export async function initCategories(getCategories) {
    const container = document.querySelector('.materials__list');
    const status = document.querySelector('.inspection__status');
    const history = [null];
    let isLoading = false;

    // Удаляет старые карточки и создаёт карточки текущего уровня.
    function renderCategories(categories) {
        container.replaceChildren();

        if (history.length > 1) {
            const backButton = document.createElement('button');
            backButton.id = 'back-button';
            backButton.type = 'button';
            backButton.textContent = '←';
            backButton.className = 'materials__button-back';
            backButton.setAttribute('aria-label', 'На уровень выше');
            backButton.addEventListener('click', handleBack);
            container.append(backButton);
        }

        const parentCategory = history.at(-1);

        const items = parentCategory?.has_model
            ? [parentCategory, ...categories]
            : categories;

        items.forEach(category => {
            const isParent = category === parentCategory;
            const label = document.createElement('label');
            label.className = 'materials__item';

            const input = document.createElement('input');
            input.type = 'radio';
            input.name = 'category';
            input.value = category.id;
            input.addEventListener('change', () => {
                if (isParent) {
                    state.selectedCategory = category;
                    updateSubmitButton();
                } else {
                    handleCategoryChange(category);
                }
            });

            const span = document.createElement('span');
            span.textContent = isParent
                ? `Выбрать: ${category.name}`
                : category.name;

            label.append(input, span);
            container.append(label);
        });
    }

    // Блокирует повторные переходы до окончания загрузки категорий.
    function setLoading(value) {
        isLoading = value;

        container.querySelectorAll('button, input').forEach(element => {
            element.disabled = value;
        });
    }

    // Сбрасывает выбранную категорию при переходе между уровнями.
    function resetCategory() {
        state.selectedCategory = null;
        updateSubmitButton();
    }

    // Открывает подкатегории или сохраняет конечную категорию с моделью.
    async function handleCategoryChange(category) {
        if (isLoading) return;

        resetCategory();

        if (!category.has_children) {
            if (category.has_model) {
                state.selectedCategory = category;
                updateSubmitButton();
            }
            return;
        }

        setLoading(true);

        try {
            const categories = await getCategories(category.id);
            history.push(category);
            renderCategories(categories);
        } catch (error) {
            status.textContent = 'Ошибка загрузки подкатегорий';
            console.error(error);

            // Позволяет повторно выбрать категорию после ошибки.
            container.querySelectorAll('input').forEach(input => {
                input.checked = false;
            });
        } finally {
            setLoading(false);
        }
    }

    // Возвращает на предыдущий уровень; история меняется только после успешного запроса.
    async function handleBack() {
        if (history.length <= 1 || isLoading) return;

        resetCategory();
        setLoading(true);

        try {
            const categories = await getCategories(history.at(-2)?.id ?? null);
            history.pop();
            renderCategories(categories);
        } catch (error) {
            status.textContent = 'Ошибка загрузки категорий';
            console.error(error);

            container.querySelectorAll('input').forEach(input => {
                input.checked = false;
            });
        } finally {
            setLoading(false);
        }
    }

    // Загружает первый уровень категорий при открытии страницы.
    try {
        renderCategories(await getCategories(null));
    } catch (error) {
        status.textContent = 'Ошибка загрузки категорий';
        console.error(error);
    }
}
