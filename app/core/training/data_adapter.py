"""
数据适配器 — 当前复用 ultralytics 数据加载，对外暴露统一接口。

扩展点：
  - 实现 BaseDataAdapter 即可完全替换数据管道，Trainer 无感知。
  - 后续自建 Dataset 时只需新写一个 CustomDataAdapter(BaseDataAdapter)。
"""

from abc import ABC, abstractmethod
import yaml

from torch.utils.data import DataLoader
from ultralytics.data.build import build_dataloader, build_yolo_dataset
from ultralytics.utils import LOGGER, IterableSimpleNamespace

from .config import TrainingConfig


# ═══════════════════════════════════════════════════════════════════════
# 抽象接口
# ═══════════════════════════════════════════════════════════════════════

class BaseDataAdapter(ABC):
    """数据加载的抽象接口。"""

    @abstractmethod
    def get_train_loader(self) -> DataLoader:
        ...

    @abstractmethod
    def get_val_loader(self) -> DataLoader:
        ...

    @property
    @abstractmethod
    def num_classes(self) -> int:
        ...


# ═══════════════════════════════════════════════════════════════════════
# Ultralytics 实现（当前使用）
# ═══════════════════════════════════════════════════════════════════════

class UltralyticsDataAdapter(BaseDataAdapter):
    """
    封装 ultralytics 数据加载，对外提供 DataLoader。
    后续替换为自建 Dataset 时，Trainer 只需换一个 Adapter 实现。
    """

    def __init__(self, config: TrainingConfig):
        self.config = config

        # 用 yaml 库解析 data.yaml
        with open(config.data_yaml, "r", encoding="utf-8") as f:
            data_dict = yaml.safe_load(f)

        self._num_classes = int(data_dict.get("nc", 0))
        if self._num_classes == 0 and isinstance(data_dict.get("names"), (list, dict)):
            self._num_classes = len(data_dict["names"])

        self._data_dict = data_dict
        self._train_loader = None
        self._val_loader = None
        self._build_loaders()

    @property
    def num_classes(self) -> int:
        return self._num_classes

    def get_train_loader(self) -> DataLoader:
        return self._train_loader

    def get_val_loader(self) -> DataLoader:
        return self._val_loader

    def _build_loaders(self):
        """委托给 ultralytics build_dataloader 构建 DataLoader"""
        data_path = self.config.data_yaml
        imgsz = self.config.imgsz
        batch = self.config.batch
        workers = self.config.workers

        # 构建 ultralytics 风格的 args namespace
        args = IterableSimpleNamespace(
            data=data_path,
            imgsz=imgsz,
            batch=batch,
            workers=workers,
            device=self.config.device,
            rect=False,
            cache=self.config.cache,
            single_cls=False,
            pad=0.0,
            # 增强参数
            hsv_h=self.config.augment.hsv_h,
            hsv_s=self.config.augment.hsv_s,
            hsv_v=self.config.augment.hsv_v,
            mosaic=self.config.augment.mosaic,
            mixup=self.config.augment.mixup,
            degrees=self.config.augment.degrees,
            translate=self.config.augment.translate,
            scale=self.config.augment.scale,
            shear=self.config.augment.shear,
            perspective=self.config.augment.perspective,
            flipud=self.config.augment.flipud,
            fliplr=self.config.augment.fliplr,
            close_mosaic=self.config.augment.close_mosaic,
            # 其他
            fraction=1.0,
            profile=False,
            overlap_mask=True,
            mask_ratio=4,
            dropout=0.0,
            nbs=64,
            seed=0,
        )

        # 训练集
        train_dataset = build_yolo_dataset(
            args,
            img_path=data_path,
            batch=batch,
            augment=self.config.augment.augment,
            stride=32,
            prefix="train: ",
        )
        self._train_loader = build_dataloader(
            train_dataset,
            batch=batch,
            workers=workers,
            shuffle=True,
            rank=-1,
        )

        # 验证集 — 无增强，可使用 rect
        val_args = IterableSimpleNamespace(**{**args.__dict__, "rect": True, "pad": 0.5})
        val_dataset = build_yolo_dataset(
            val_args,
            img_path=data_path,
            batch=batch * 2,
            augment=False,
            stride=32,
            prefix="val: ",
        )
        self._val_loader = build_dataloader(
            val_dataset,
            batch=batch * 2,
            workers=workers,
            shuffle=False,
            rank=-1,
        )
