from torch import nn
import segmentation_models_pytorch as smp


def create_unet(
    in_channels: int,
    classes: int,
    meta_parameters: dict
) -> nn.Module:
    return smp.Unet(
        encoder_name=meta_parameters["encoder_name"],
        encoder_weights=None,
        encoder_depth=meta_parameters["encoder_depth"],
        decoder_channels=tuple(meta_parameters["decoder_channels"]),
        in_channels=in_channels,
        classes=classes,
        activation=None
    )


architectures = {
    "unet": create_unet
}