from ..postprocessing.common import sigmoid
from ..postprocessing.masks import mask_to_rle, restore_mask, threshold_mask
from ..targets import image_size, rle_result


def multilabel_segmentation(outputs, transform_info, class_mapping, threshold=0.5):
    """Принимает логиты одного изображения в формате HWC."""
    probabilities = sigmoid(outputs)

    masks = threshold_mask(probabilities, threshold)
    masks = restore_mask(masks, transform_info)

    targets = {}
    for class_index, defect_id in class_mapping.items():
        mask = masks[:, :, class_index]
        if mask.any():
            targets[defect_id] = mask_to_rle(mask)

    width, height = transform_info.original_size
    return rle_result(
        image_size=image_size(width=width, height=height), targets=targets
    )
