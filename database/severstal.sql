-- Однократная загрузка при создании БД. Запускать через psql.
\set ON_ERROR_STOP on
BEGIN;

SELECT to_regnamespace('inference') IS NOT NULL AS inference
\gset

-- Общие данные
INSERT INTO common.datasets(name, download_link, dataset_path)
VALUES ('Severstal', 'https://www.kaggle.com/competitions/severstal-steel-defect-detection',
        '/app/storage/datasets/severstal/train_images')
RETURNING id AS dataset_id
\gset

-- Индексы выходных каналов модели (ClassId Severstal минус один).
CREATE TEMP TABLE steel_classes (
    class_index integer PRIMARY KEY,
    name text NOT NULL UNIQUE
) ON COMMIT DROP;

INSERT INTO steel_classes (class_index, name) VALUES
    (0, 'Язвенность поверхности'),
    (1, 'Сетка трещин'),
    (2, 'Царапины'),
    (3, 'Пятна');

INSERT INTO common.defect_types (name)
SELECT name FROM steel_classes ORDER BY class_index
ON CONFLICT (name) DO NOTHING;

\if :inference
-- Категории и активная модель
INSERT INTO inference.categories(name) VALUES ('Металл')
RETURNING id AS metal_id
\gset

INSERT INTO inference.categories(name, parent_category_id) VALUES ('Сталь', :metal_id)
RETURNING id AS steel_id
\gset

INSERT INTO inference.models (
    category_id, model_format_id, architecture_id, channel_type_id, target_type_id,
    train_dataset_id, model_path, image_size, normalization_mean, normalization_std,
    meta_parameters, version, in_production
) VALUES (
    :steel_id,
    (SELECT id FROM inference.model_formats WHERE format = 'pytorch'),
    (SELECT id FROM inference.model_architectures WHERE name = 'unet'),
    (SELECT id FROM inference.channel_types WHERE name = 'rgb'),
    (SELECT id FROM inference.target_types WHERE name = 'rle'),
    :dataset_id, '/app/storage/models/unet_resnet34.pth', (1600, 256),
    ARRAY[0.485,0.456,0.406], ARRAY[0.229,0.224,0.225],
    '{"encoder_name":"resnet34","encoder_depth":5,"decoder_channels":[256,128,64,32,16],"threshold":0.5}',
    'exp03', true
) RETURNING id AS model_id
\gset

INSERT INTO inference.model_defect_types(model_id, defect_type_id, class_index)
SELECT :model_id, d.id, c.class_index
FROM steel_classes c
JOIN common.defect_types d ON d.name = c.name;
\endif

COMMIT;