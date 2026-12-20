const API_URL = '/api';

// Запрашивает категории верхнего уровня или дочерние категории по ID.
export async function getCategories(parentId = null) {
    const response = await fetch(`${API_URL}/categories`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            parent_category_id: parentId
        })
    });

    if (!response.ok) {
        throw new Error('Ошибка получения категорий');
    }

    return response.json();
}

// Отправляет фотографию и ID категории на сервер и возвращает JSON с дефектами.
export async function detectDefects(categoryId, file) {
    const formData = new FormData();

    formData.append('category_id', categoryId);
    formData.append('image', file);

    const response = await fetch(`${API_URL}/detect`, {
        method: 'POST',
        body: formData
    });

    if (!response.ok) {
        throw new Error('Ошибка анализа изображения');
    }

    return response.json();
}
