from torchvision import models
import torch

from ..models.model_registry import register_model
from ..config.settings import CONFIG
from ..utils.exceptions import ServerError


device = torch.device(CONFIG.DEVICE)


def _load_resnet(model_type, num_classes, weight_path):
    try:
        if model_type == "resnet50":
            model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        else:
            model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)

        model.fc = torch.nn.Linear(model.fc.in_features, num_classes)

        state_dict = torch.load(weight_path, map_location=device)
        model.load_state_dict(state_dict)

        model.to(device)
        model.eval()

        return model

    except Exception as e:
        raise ServerError(f"模型加载失败: {weight_path}, 原因: {e}")


@register_model("pneumonia", model_type="classification")
def load_pneumonia_model():
    return _load_resnet(
        model_type="resnet50",
        num_classes=1,
        weight_path=CONFIG.PNEUMONIA_MODEL_PATH
    )


@register_model("brain_tumor", model_type="classification")
def load_brain_model():
    return _load_resnet(
        model_type="resnet18",
        num_classes=4,
        weight_path=CONFIG.BRAIN_MODEL_PATH
    )


@register_model("kidney", model_type="classification")
def load_kidney_model():
    return _load_resnet(
        model_type="resnet18",
        num_classes=4,
        weight_path=CONFIG.KIDNEY_MODEL_PATH
    )