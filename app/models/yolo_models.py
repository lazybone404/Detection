from ultralytics import YOLO
from ..models.model_registry import register_model
from ..config.settings import CONFIG


@register_model("yolo")
def load_yolo_chest():
    return YOLO(CONFIG.YOLO_CHEST_PATH)


@register_model("yolo_brain")
def load_yolo_brain():
    return YOLO(CONFIG.YOLO_BRAIN_PATH)