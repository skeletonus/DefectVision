from .dataset import dataset, CLS, BBOX, POLYGON, RLE
from ..validator import validator

from collections import Counter
import pandas as pd

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator


class dataset_analyzer:
    @staticmethod
    def meta_analyze(
        ds: dataset
    ) -> dict:
        validator.validate_object(ds, dataset)

        results = {}

        # задача и тип таргета в датасете
        results['task type'] = ds.task
        results['target type'] = ds.target_type

        # число картинок в директории и ее размер
        results['images in directory'] = sum(1 for _ in ds.images_dir.iterdir())
        results['images directory size'] = sum(file.stat().st_size for file in ds.images_dir.iterdir())

        df = ds.targets_df
        # число картинок в датасете
        results['images in dataset'] = len(df) 

        # размерность датафрейма таргетов и занимаемая память
        results['dataframe shape'] = df.shape
        results['dataframe memory'] = df.memory_usage(deep=True).sum()

        # количество пропущенных значений по столбцам
        results['missing values'] = df.isna().sum().to_dict()

        # количество дубликатов изображений
        results['duplicates'] = df['image'].apply(lambda img: img.path).duplicated().sum()

        # пример записи
        results['row example'] = ds.targets_df.iloc[0].to_dict()

        # типы данных столбцов
        results['column types'] = df.dtypes.astype(str).to_dict()

        # каналы картинок и размеры
        shapes = Counter()
        channels = Counter()
        formats = Counter()

        for img in df['image']:
            shape, channel = img.get_info(ds.images_dir)

            shapes[shape] += 1
            channels[channel] += 1
            formats[img.path.suffix.lower()] += 1

        results['image shapes'] = dict(shapes)
        results['image channels'] = dict(channels)
        results['image formats'] = dict(formats)

        # количество изображений без дефектов
        results['images without defects'] = sum(
            len(target) == 0
            for target in df['targets']
        )

        return results

    @staticmethod
    def _bar_plot(
        statistics: dict,
        title: str,
        xlabel: str,
        ylabel: str,
        top_n: int | None = 15,
        show_other: bool = True
    ) -> Figure:

        if top_n is not None and len(statistics) > top_n:
            items = sorted(
                statistics.items(),
                key=lambda item: item[1],
                reverse=True
            )

            statistics = dict(items[:top_n])

            if show_other:
                statistics['Other'] = sum(
                    value for _, value in items[top_n:]
                )

        fig, ax = plt.subplots(figsize=(8, 5))

        bars = ax.bar(
            [str(key) for key in statistics.keys()],
            list(statistics.values())
        )

        ax.bar_label(bars, padding=3)
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.margins(y=0.15)

        fig.tight_layout()

        return fig

    @staticmethod
    def get_defect_classes(ds: dataset) -> set[int]:
        """
        Возвращает множество уникальных классов дефектов, представленных в датасете.
        """
        validator.validate_object(ds, dataset)

        classes = set()

        for target in ds.targets_df['targets']:
            classes.update(target)

        return classes

    @staticmethod
    def dist_defect_class(
        ds: dataset,
        top_n: int | None = 15,
        show_other: bool = True
    ) -> tuple[dict[int, int], Figure]:
        """
        Возвращает распределение количества дефектов по классам
        и соответствующую столбчатую диаграмму.

        CLS — количество изображений с соответствующим классом.
        BBOX — количество ограничивающих рамок.
        POLYGON — количество полигонов.
        RLE — количество связных компонент масок.

        Ключ словаря — идентификатор класса.
        Значение — количество дефектов данного класса.
        """
        validator.validate_object(ds, dataset)

        if top_n is not None:
            validator.validate_int(top_n, ge=1)

        validator.validate_object(show_other, bool)

        counts = Counter()

        if ds.target_type == CLS:
            for target in ds.targets_df['targets']:
                counts.update(set(target))

        elif ds.target_type in (BBOX, POLYGON):
            for target in ds.targets_df['targets']:
                for class_id, annotations in target.items():
                    counts[class_id] += len(annotations)

        elif ds.target_type == RLE:
            for img, target in ds.targets_df[
                ['image', 'targets']
            ].itertuples(index=False, name=None):

                shape, _ = img.get_info(ds.images_dir)

                for class_id, annotation in target.items():
                    counts[class_id] += len(annotation.to_mask(shape).to_bboxes())

        else:
            raise ValueError('Unsupported target type')

        statistics = dict(sorted(counts.items()))

        fig = dataset_analyzer._bar_plot(
            statistics,
            'Defect class distribution',
            'Class ID',
            'Number of images' if ds.target_type == CLS
            else 'Number of defects',
            top_n,
            show_other
        )

        return statistics, fig

    @staticmethod
    def dist_images_by_class(
        ds: dataset,
        top_n: int | None = 15,
        show_other: bool = True
    ) -> tuple[dict[int, int], Figure]:
        """
        Возвращает распределение количества изображений по классам
        дефектов и соответствующую столбчатую диаграмму.

        Ключ словаря – идентификатор класса.
        Значение – количество изображений, содержащих хотя бы
        один дефект данного класса.
        """
        validator.validate_object(ds, dataset)

        if top_n is not None:
            validator.validate_int(top_n, ge=1)

        validator.validate_object(show_other, bool)

        counts = Counter()

        for target in ds.targets_df['targets']:
            counts.update(set(target))

        statistics = dict(sorted(counts.items()))

        fig = dataset_analyzer._bar_plot(
            statistics,
            'Image distribution by class',
            'Class ID',
            'Number of images',
            top_n,
            show_other
        )

        return statistics, fig

    @staticmethod
    def dist_classes_count(
        ds: dataset,
        top_n: int | None = 15,
        show_other: bool = True
    ) -> tuple[dict[int, int], Figure]:
        """
        Возвращает распределение количества различных классов
        дефектов на изображениях и столбчатую диаграмму.

        Ключ словаря – количество различных классов на изображении.
        Значение – количество изображений с таким числом классов.

        Ключ 0 соответствует изображениям без дефектов.
        """
        validator.validate_object(ds, dataset)

        if top_n is not None:
            validator.validate_int(top_n, ge=1)

        validator.validate_object(show_other, bool)

        counts = Counter()

        for target in ds.targets_df['targets']:
            counts[len(set(target))] += 1

        statistics = dict(sorted(counts.items()))

        fig = dataset_analyzer._bar_plot(
            statistics,
            'Number of classes per image',
            'Number of classes',
            'Number of images',
            top_n,
            show_other
        )

        return statistics, fig

    @staticmethod
    def class_cooccurrence(
        ds: dataset
    ) -> tuple[pd.DataFrame, Figure]:
        """
        Возвращает матрицу совместной встречаемости классов
        дефектов и её визуализацию в виде тепловой карты.

        Строки и столбцы соответствуют идентификаторам классов.
        Значение ячейки – количество изображений, содержащих
        одновременно оба класса.

        Главная диагональ содержит количество изображений
        с соответствующим классом.
        """
        validator.validate_object(ds, dataset)

        classes = sorted(dataset_analyzer.get_defect_classes(ds))

        matrix = pd.DataFrame(
            0,
            index=classes,
            columns=classes,
            dtype='int64'
        )

        for target in ds.targets_df['targets']:
            labels = list(set(target))
            matrix.loc[labels, labels] += 1

        fig, ax = plt.subplots(figsize=(8, 7))

        ax.set_title('Class co-occurrence matrix')
        ax.set_xlabel('Class ID')
        ax.set_ylabel('Class ID')

        if matrix.empty:
            ax.axis('off')
            ax.text(
                0.5, 0.5, 'No classes',
                ha='center', va='center'
            )

        else:
            values = matrix.to_numpy()
            max_count = values.max()

            heatmap = ax.imshow(values, cmap='Blues', vmin=0)

            ax.set_xticks(range(len(classes)), labels=classes)
            ax.set_yticks(range(len(classes)), labels=classes)

            for i in range(len(classes)):
                for j in range(len(classes)):
                    ax.text(
                        j, i, str(values[i, j]),
                        ha='center',
                        va='center',
                        color='white'
                        if values[i, j] > max_count / 2
                        else 'black'
                    )

            fig.colorbar(
                heatmap,
                ax=ax,
                label='Number of images'
            )

        fig.tight_layout()

        return matrix, fig