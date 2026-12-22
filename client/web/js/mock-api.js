// Временные данные для проверки интерфейса без сервера.
const categories = {
    root: [
        { id: 1, name: 'Металл', has_children: true, has_model: true },
        { id: 2, name: 'Бетон', has_children: false, has_model: true },
        { id: 3, name: 'Пластик', has_children: false, has_model: true }, 
    ],

    1: [
        { id: 4, name: 'Сталь', has_children: true, has_model: false },
        { id: 5, name: 'Алюминий', has_children: false, has_model: true }
    ],

    4: [
        { id: 6, name: 'Шлифованная сталь', has_children: false, has_model: true },
        { id: 7, name: 'Нержавеющая сталь', has_children: false, has_model: true }
    ]
};

// Имитирует ответ эндпоинта /categories для выбранного родителя.
export async function getCategories(parentId = null) {
    return categories[parentId ?? 'root'] ?? [];
}

// Имитирует /detect: возвращает тестовую рамку, а не настоящий диагноз.
export async function detectDefects(categoryId, file) {
    const bitmap = await createImageBitmap(file);
    const { width, height } = bitmap;
    bitmap.close();

    return {
        image_size: { width, height },
        target_type: 'bbox',
        targets: {
            1: [[
                width * 0.25,
                height * 0.25,
                width * 0.75,
                height * 0.75
            ]]
        },
        defect_names: {
            1: 'Тестовый дефект'
        }
    };
}
