import os
import torch


class BaseConfig:
    """基础配置（所有环境通用）"""

    # 路径配置
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    UPLOAD_DATASET_DIR = os.path.join(BASE_DIR, "uploaded_datasets")
    UPLOAD_MODEL_DIR = os.path.join(BASE_DIR, "uploaded_models")
    TRAINED_MODELS_DIR = os.path.join(BASE_DIR, "trained_models")
    RUNS_DIR = os.path.join(BASE_DIR, "runs")

    # YOLO模型
    MODEL_SIZES = ["n", "s", "m", "l", "x"]
    MODEL_PATHS = {size: f"yolo11{size}.pt" for size in MODEL_SIZES}
    MODEL_DIR = os.path.join(BASE_DIR, "weights_models")

    YOLO_CHEST_PATH = os.path.join(MODEL_DIR, "yl_chest.pt")
    YOLO_BRAIN_PATH = os.path.join(MODEL_DIR, "yl_brain.pt")

    PNEUMONIA_MODEL_PATH = os.path.join(MODEL_DIR, "pneumonia_model.pth")
    BRAIN_MODEL_PATH = os.path.join(MODEL_DIR, "brain_tumor_model.pth")
    KIDNEY_MODEL_PATH = os.path.join(MODEL_DIR, "kidney_model.pth")

    # 设备
    DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

    # 日志
    LOG_FILE = os.path.join(BASE_DIR, "training_logs.txt")

    # 默认训练参数
    DEFAULT_TRAIN_CONFIG = {
        "epochs": 50,
        "batch": 16,
        "imgsz": 640,
        "lr0": 0.01,
        "optimizer": "SGD",
        "momentum": 0.937,
        "weight_decay": 0.0005,
        "warmup_epochs": 3,
        "warmup_momentum": 0.8,
        "warmup_bias_lr": 0.1,
        "hsv_h": 0.015,
        "hsv_s": 0.7,
        "hsv_v": 0.4,
        "mosaic": 1.0,
        "mixup": 0.1,
        "augment": True,
        "rect": False,
        "cache": False,
        "project": "runs",
        "name": "",
        "exist_ok": False,
        "device": DEVICE,
        "model_size": "n"
    }


class DevConfig(BaseConfig):
    DEBUG = True


class ProdConfig(BaseConfig):
    DEBUG = False


# 默认使用开发环境
CONFIG = DevConfig()