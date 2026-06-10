"""
训练配置 dataclass — 类型安全的配置对象，从字典构建，含完整默认值。

扩展点：
  - 新增参数只需加一个 field，前端 JSON 中传对应 key 即可。
  - 不需要改其他模块，因为各模块只取自己关心的 field。
"""

import os
import torch
from dataclasses import dataclass, field
from typing import Union


@dataclass
class LossConfig:
    """损失函数配置 — 可独立传递给 LossBuilder"""
    box_type: str = "CIoU"          # CIoU / GIoU / DIoU / SIoU
    cls_type: str = "BCE"           # BCE / Focal
    box_weight: float = 7.5
    cls_weight: float = 0.5
    dfl_weight: float = 1.5
    focal_gamma: float = 1.5        # Focal Loss gamma
    focal_alpha: float = 0.25       # Focal Loss alpha
    label_smoothing: float = 0.0


@dataclass
class OptimizerConfig:
    """优化器配置"""
    optimizer: str = "SGD"          # SGD / Adam / AdamW
    lr0: float = 0.01               # 初始学习率
    lrf: float = 0.01               # 最终学习率 = lr0 * lrf
    momentum: float = 0.937
    weight_decay: float = 0.0005
    nbs: int = 64                   # 标称 batch size（用于 lr 线性缩放）


@dataclass
class SchedulerConfig:
    """学习率调度 + 预热配置"""
    scheduler: str = "cosine"       # cosine / linear / step / plateau
    warmup_epochs: int = 3
    warmup_momentum: float = 0.8
    warmup_bias_lr: float = 0.1
    cos_lr: bool = True             # cos_lr=True 则使用 cosine scheduler
    step_milestones: tuple = (60, 80)  # step scheduler 的里程碑
    step_gamma: float = 0.1         # step scheduler 的衰减因子


@dataclass
class AugConfig:
    """数据增强配置"""
    hsv_h: float = 0.015
    hsv_s: float = 0.7
    hsv_v: float = 0.4
    mosaic: float = 1.0             # mosaic 概率
    mixup: float = 0.1              # mixup 概率
    degrees: float = 0.0            # 旋转角度
    translate: float = 0.1          # 平移比例
    scale: float = 0.5              # 缩放增益
    shear: float = 0.0              # 剪切
    perspective: float = 0.0        # 透视
    flipud: float = 0.0             # 垂直翻转概率
    fliplr: float = 0.5             # 水平翻转概率
    augment: bool = True
    close_mosaic: int = 10          # 最后 N epoch 关闭 mosaic


@dataclass
class TrainingConfig:
    """
    训练配置 — 所有可自定义参数的入口。

    用法:
        config = TrainingConfig.from_dict(request_json)
        config = TrainingConfig(**kwargs)
    """

    # ── 数据集 ──────────────────────────────────────
    data_yaml: str = ""
    imgsz: int = 640
    batch: int = 16
    workers: int = 8
    rect: bool = False              # 矩形训练
    cache: bool = False             # 缓存图片到内存

    # ── 模型 ────────────────────────────────────────
    model_size: str = "n"           # n / s / m / l / x

    # ── 训练超参 ────────────────────────────────────
    epochs: int = 100
    amp: bool = True                # 混合精度
    ema: bool = True                # 指数移动平均
    ema_decay: float = 0.9999
    gradient_clip: float = 0.0      # 梯度裁剪（0=关闭）
    save_period: int = 10           # 每 N epoch 保存 checkpoint
    patience: int = 0               # 早停（0=关闭）

    # ── 子系统配置 ──────────────────────────────────
    loss: LossConfig = field(default_factory=LossConfig)
    optimizer: OptimizerConfig = field(default_factory=OptimizerConfig)
    scheduler: SchedulerConfig = field(default_factory=SchedulerConfig)
    augment: AugConfig = field(default_factory=AugConfig)

    # ── 系统 ────────────────────────────────────────
    device: str = ""
    project: str = "runs/train"
    name: str = "exp"
    exist_ok: bool = False

    def __post_init__(self):
        if not self.device:
            self.device = "cuda:0" if torch.cuda.is_available() else "cpu"

    def to_train_args(self, dataset_path: str) -> dict:
        """
        将配置转为 ultralytics model.train() 兼容的参数 dict。
        仅在 DataAdapter 数据加载阶段使用。
        """
        return {
            "data": dataset_path,
            "imgsz": self.imgsz,
            "batch": self.batch,
            "epochs": self.epochs,
            "workers": self.workers,
            "device": self.device,
            "project": self.project,
            "name": self.name,
            "exist_ok": self.exist_ok,
            "rect": self.rect,
            "cache": self.cache,
            # 增强参数
            "hsv_h": self.augment.hsv_h,
            "hsv_s": self.augment.hsv_s,
            "hsv_v": self.augment.hsv_v,
            "mosaic": self.augment.mosaic,
            "mixup": self.augment.mixup,
            "degrees": self.augment.degrees,
            "translate": self.augment.translate,
            "scale": self.augment.scale,
            "shear": self.augment.shear,
            "perspective": self.augment.perspective,
            "flipud": self.augment.flipud,
            "fliplr": self.augment.fliplr,
            "augment": self.augment.augment,
            "close_mosaic": self.augment.close_mosaic,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "TrainingConfig":
        """从字典构建配置对象，兼容现有 API 的 JSON body"""
        loss_kwargs = {}
        opt_kwargs = {}
        sched_kwargs = {}
        aug_kwargs = {}

        # 提取子系统字段
        loss_fields = {f.name for f in LossConfig.__dataclass_fields__.values()}
        opt_fields = {f.name for f in OptimizerConfig.__dataclass_fields__.values()}
        sched_fields = {f.name for f in SchedulerConfig.__dataclass_fields__.values()}
        aug_fields = {f.name for f in AugConfig.__dataclass_fields__.values()}

        top_fields = {}
        for k, v in d.items():
            if k == "lr0":
                opt_kwargs["lr0"] = v
            elif k == "lrf":
                opt_kwargs["lrf"] = v
            elif k in loss_fields:
                loss_kwargs[k] = v
            elif k in opt_fields:
                opt_kwargs[k] = v
            elif k in sched_fields:
                sched_kwargs[k] = v
            elif k in aug_fields:
                aug_kwargs[k] = v
            elif k == "dataset_path":
                top_fields["data_yaml"] = v
            elif k == "model_name":
                top_fields["name"] = v
            elif k == "momentum":
                opt_kwargs["momentum"] = v
            elif k == "weight_decay":
                opt_kwargs["weight_decay"] = v
            elif k == "warmup_epochs":
                sched_kwargs["warmup_epochs"] = int(v) if v else 3
            elif k == "warmup_momentum":
                sched_kwargs["warmup_momentum"] = v
            elif k == "warmup_bias_lr":
                sched_kwargs["warmup_bias_lr"] = v
            elif k == "optimizer":
                opt_kwargs["optimizer"] = v
            elif k == "model_size":
                top_fields["model_size"] = v
            elif k == "cos_lr":
                sched_kwargs["cos_lr"] = v
            elif k == "patience":
                top_fields["patience"] = int(v) if v else 0
            elif k == "close_mosaic":
                aug_kwargs["close_mosaic"] = int(v) if v else 10
            elif k == "amp":
                top_fields["amp"] = bool(v)
            elif k == "gradient_clip":
                top_fields["gradient_clip"] = float(v) if v else 0.0
            elif k in {"task_id", "project"}:
                top_fields[k] = v
            else:
                top_fields[k] = v

        return cls(**top_fields,
                   loss=LossConfig(**loss_kwargs) if loss_kwargs else LossConfig(),
                   optimizer=OptimizerConfig(**opt_kwargs) if opt_kwargs else OptimizerConfig(),
                   scheduler=SchedulerConfig(**sched_kwargs) if sched_kwargs else SchedulerConfig(),
                   augment=AugConfig(**aug_kwargs) if aug_kwargs else AugConfig())
