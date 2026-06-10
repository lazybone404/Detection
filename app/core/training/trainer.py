"""
YOLOTrainer — 核心训练循环，纯 PyTorch 实现。

扩展点：
  - 所有组件通过构造函数注入，可逐个替换
  - 训练循环的每个阶段都有回调事件
  - _train_one_epoch / _validate 可被子类覆盖
"""

import os
import time
import math
import torch
import torch.nn as nn
from torch.cuda.amp import GradScaler
from copy import deepcopy
from typing import Optional

from ultralytics import YOLO

from .config import TrainingConfig
from .data_adapter import BaseDataAdapter, UltralyticsDataAdapter
from .loss import YOLOLoss, LossBuilder
from .optimizer import OptimizerBuilder, SchedulerBuilder, WarmupScheduler
from .callbacks import (
    CallbackManager, build_training_callbacks,
    EVENT_TRAIN_START, EVENT_BATCH_END, EVENT_EPOCH_END,
    EVENT_VAL_END, EVENT_TRAIN_END, EVENT_ERROR, EVENT_CHECKPOINT,
)
from .checkpoint import CheckpointManager, Checkpoint
from .validator import Validator, compute_fitness


class ModelEMA:
    """指数移动平均（Exponential Moving Average）"""

    def __init__(self, model: nn.Module, decay: float = 0.9999):
        self.ema = deepcopy(model).eval()
        self.decay = decay
        self.ema_state_dict = self.ema.state_dict(keep_vars=True)
        for p in self.ema.parameters():
            p.requires_grad_(False)

    @torch.no_grad()
    def update(self, model: nn.Module):
        model_state = model.state_dict()
        for k, v in self.ema_state_dict.items():
            if v.dtype.is_floating_point and k in model_state:
                v.lerp_(model_state[k].to(v.device), 1.0 - self.decay)

    @torch.no_grad()
    def update_attrs(self, model: nn.Module, attrs: list = None):
        """复制非参数属性到 EMA 模型"""
        for attr in (attrs or ["nc", "names", "stride"]):
            if hasattr(model, attr):
                setattr(self.ema, attr, getattr(model, attr))

    def state_dict(self) -> dict:
        return {"ema": self.ema.state_dict(), "decay": self.decay}

    def load_state_dict(self, state_dict: dict):
        self.ema.load_state_dict(state_dict["ema"])
        self.decay = state_dict.get("decay", self.decay)


class YOLOTrainer:
    """
    自定义 YOLO 训练器 — 完全透明的 PyTorch 训练循环。

    所有组件通过构造函数注入，可逐个替换：

        trainer = YOLOTrainer(
            model_path="yolo11n.pt",
            config=config,
            data_adapter=my_adapter,      # 继承 BaseDataAdapter
            loss_fn=my_loss,              # nn.Module
            log_queue=log_queue,
            task_id="train_001",
        )
        trainer.train()
    """

    def __init__(
        self,
        model_path: str,
        config: TrainingConfig,
        data_adapter: Optional[BaseDataAdapter] = None,
        loss_fn: Optional[nn.Module] = None,
        log_queue=None,
        task_id: str = "unknown",
        callback_manager: Optional[CallbackManager] = None,
    ):
        self.config = config
        self.model_path = model_path
        self.log_queue = log_queue
        self.task_id = task_id
        self.current_epoch = 0
        self.best_fitness = 0.0
        self.should_stop = False

        # ── 设备 ─────────────────────────────────────
        self.device = torch.device(config.device)

        # ── 加载模型 ─────────────────────────────────
        self.yolo = YOLO(model_path)
        self.model: nn.Module = self.yolo.model
        self.model.to(self.device)

        # 获取类别数
        if hasattr(self.model, "nc"):
            self.num_classes = self.model.nc
        elif hasattr(self.yolo, "names"):
            self.num_classes = len(self.yolo.names)
        else:
            self.num_classes = 1

        # ── 数据适配器 ───────────────────────────────
        if data_adapter is None:
            data_adapter = UltralyticsDataAdapter(config)
            self.num_classes = max(self.num_classes, data_adapter.num_classes)
        self.data_adapter = data_adapter
        self.train_loader = data_adapter.get_train_loader()
        self.val_loader = data_adapter.get_val_loader()

        # 估算每 epoch 的 batch 数
        self.batches_per_epoch = len(self.train_loader)

        # ── 损失函数 ─────────────────────────────────
        if loss_fn is None:
            loss_fn = LossBuilder.build(config.loss, self.num_classes)
        self.loss_fn = loss_fn

        # ── 优化器 ───────────────────────────────────
        self.optimizer = OptimizerBuilder.build(
            self.model, config.optimizer, config.batch
        )

        # ── 学习率调度 ───────────────────────────────
        self.warmup_scheduler: WarmupScheduler = SchedulerBuilder.build(
            self.optimizer, config.scheduler, config.optimizer,
            epochs=config.epochs,
            batches_per_epoch=self.batches_per_epoch,
        )

        # ── EMA ──────────────────────────────────────
        self.ema: Optional[ModelEMA] = None
        if config.ema:
            self.ema = ModelEMA(self.model, decay=config.ema_decay)

        # ── AMP ──────────────────────────────────────
        self.scaler: Optional[GradScaler] = None
        if config.amp and self.device.type == "cuda":
            self.scaler = GradScaler()

        # ── 回调 ─────────────────────────────────────
        if callback_manager is None:
            from .callbacks import build_training_callbacks
            from ..train_log_service import TrainLogService
            callback_manager = build_training_callbacks(
                log_queue, task_id, train_log_service=TrainLogService
            )
        self.callbacks = callback_manager

        # ── Checkpoint ───────────────────────────────
        save_dir = os.path.join(config.project, config.name, "weights")
        self.checkpoint_manager = CheckpointManager(save_dir)

        # ── Validator ────────────────────────────────
        self.validator = Validator(
            self.model, self.val_loader, str(self.device), self.num_classes
        )

    # ═══════════════════════════════════════════════════════════════════
    # 训练主循环
    # ═══════════════════════════════════════════════════════════════════

    def train(self):
        """主训练循环"""
        start_epoch = self.current_epoch

        self.callbacks.trigger(EVENT_TRAIN_START, self)

        for epoch in range(start_epoch, self.config.epochs):
            if self.should_stop:
                break

            self.current_epoch = epoch

            # ── 训练一个 epoch ────────────────────────
            self._train_one_epoch(epoch)

            # ── 验证 ─────────────────────────────────
            val_metrics = {}
            if self.val_loader is not None and len(self.val_loader) > 0:
                # 使用 EMA 模型验证（如果启用）
                val_model = self.ema.ema if self.ema else self.model
                validator = Validator(val_model, self.val_loader, str(self.device), self.num_classes)
                val_metrics = validator.validate()

            self.callbacks.trigger(EVENT_VAL_END, self, epoch, val_metrics)

            # ── 学习率调度 ────────────────────────────
            plateau_loss = val_metrics.get("val_loss", None)
            self.warmup_scheduler.step_epoch(val_loss=plateau_loss)

            # ── Fitness ──────────────────────────────
            fitness = compute_fitness(val_metrics) if val_metrics else 0.0

            # ── Checkpoint ───────────────────────────
            is_best = fitness > self.best_fitness
            if is_best:
                self.best_fitness = fitness

            if (epoch + 1) % self.config.save_period == 0 or is_best:
                self._save_checkpoint(epoch, fitness, is_best)

            # ── 早停 ─────────────────────────────────
            if self.config.patience > 0:
                if is_best:
                    self._patience_counter = 0
                else:
                    self._patience_counter = getattr(self, "_patience_counter", 0) + 1
                if self._patience_counter >= self.config.patience:
                    self.callbacks.trigger(EVENT_TRAIN_END, self)
                    return

            self.callbacks.trigger(EVENT_EPOCH_END, self, epoch, val_metrics)

        self.callbacks.trigger(EVENT_TRAIN_END, self)

    # ═══════════════════════════════════════════════════════════════════
    # 单 epoch 训练
    # ═══════════════════════════════════════════════════════════════════

    def _train_one_epoch(self, epoch: int):
        """单 epoch 训练循环"""
        self.model.train()

        for batch_idx, batch in enumerate(self.train_loader):
            if self.should_stop:
                break

            # ── 准备数据 ──────────────────────────────
            imgs, targets = self._prepare_batch(batch)

            # ── Forward ───────────────────────────────
            with torch.cuda.amp.autocast(enabled=self.scaler is not None):
                # 使用模型内置训练 forward（带 targets → 返回 loss）
                loss, loss_items = self.model(imgs, targets)
                if isinstance(loss, (list, tuple)):
                    loss = loss[0]

            # ── Backward ──────────────────────────────
            if self.scaler:
                self.scaler.scale(loss).backward()
            else:
                loss.backward()

            # ── 梯度裁剪 ──────────────────────────────
            if self.config.gradient_clip > 0:
                if self.scaler:
                    self.scaler.unscale_(self.optimizer)
                torch.nn.utils.clip_grad_norm_(
                    self.model.parameters(), self.config.gradient_clip
                )

            # ── 优化器步进 ────────────────────────────
            if self.scaler:
                self.scaler.step(self.optimizer)
                self.scaler.update()
            else:
                self.optimizer.step()
            self.optimizer.zero_grad()

            # ── EMA ──────────────────────────────────
            if self.ema:
                self.ema.update(self.model)

            # ── Batch 级预热 ──────────────────────────
            self.warmup_scheduler.step_batch()

            # ── 回调 ─────────────────────────────────
            self.callbacks.trigger(EVENT_BATCH_END, self, batch_idx, loss_items)

    # ═══════════════════════════════════════════════════════════════════
    # 辅助方法
    # ═══════════════════════════════════════════════════════════════════

    def _prepare_batch(self, batch) -> tuple:
        """
        准备一个 batch：提取图片和目标，移至 device。

        兼容 ultralytics DataLoader 的 batch 格式（dict）。
        """
        # 处理 batch 是 dict 的情况
        if isinstance(batch, dict):
            imgs = batch.get("img", batch.get("images"))
            batch_idx_tensor = batch.get("batch_idx")
            cls = batch.get("cls")
            bboxes = batch.get("bboxes")

            if imgs is not None:
                imgs = imgs.to(self.device)
                if isinstance(imgs, (list, tuple)):
                    imgs = imgs[0]

            # 构建 ultralytics 格式的 targets
            if batch_idx_tensor is not None and cls is not None and bboxes is not None:
                # ultralytics 格式: [batch_idx, cls, x, y, w, h] 拼接
                targets = torch.cat((batch_idx_tensor, cls, bboxes), dim=1)
                targets = targets.to(self.device)
            else:
                targets = None
        elif isinstance(batch, (list, tuple)):
            imgs = batch[0].to(self.device)
            targets = batch[1].to(self.device) if len(batch) > 1 else None
        else:
            imgs = batch.to(self.device)
            targets = None

        return imgs, targets

    def _save_checkpoint(self, epoch: int, fitness: float, is_best: bool):
        """保存 checkpoint"""
        ckpt = Checkpoint(
            epoch=epoch,
            model_state=self.ema.ema.state_dict() if self.ema else self.model.state_dict(),
            optimizer_state=self.optimizer.state_dict(),
            ema_state=self.ema.state_dict() if self.ema else None,
            scaler_state=self.scaler.state_dict() if self.scaler else None,
            scheduler_state=None,  # WarmupScheduler 暂无序列化
            config={},
            best_fitness=self.best_fitness,
        )
        self.checkpoint_manager.save(ckpt, is_best=is_best)
        if (epoch + 1) % (self.config.save_period * 3) == 0:
            self.checkpoint_manager.cleanup(keep_best=3)
        self.callbacks.trigger(EVENT_CHECKPOINT, self, epoch, is_best)

    def resume(self, checkpoint_path: str = None):
        """
        从 checkpoint 恢复训练。
        调用此方法后再调用 train() 会从断点继续。
        """
        ckpt = None
        if checkpoint_path:
            ckpt = self.checkpoint_manager.load(checkpoint_path)
        else:
            ckpt = self.checkpoint_manager.load_last()
            if ckpt is None:
                ckpt = self.checkpoint_manager.load_best()

        if ckpt is None:
            return False

        # 恢复模型权重
        if ckpt.ema_state:
            self.ema = ModelEMA(self.model, decay=self.config.ema_decay)
            self.ema.load_state_dict(ckpt.ema_state)
            self.ema.ema.to(self.device)
        elif ckpt.model_state:
            self.model.load_state_dict(ckpt.model_state)

        # 恢复优化器
        if ckpt.optimizer_state:
            self.optimizer.load_state_dict(ckpt.optimizer_state)

        # 恢复 scaler
        if ckpt.scaler_state and self.scaler:
            self.scaler.load_state_dict(ckpt.scaler_state)

        # 恢复 epoch
        self.current_epoch = ckpt.epoch + 1
        self.best_fitness = ckpt.best_fitness

        return True

    def stop(self):
        """优雅停止训练"""
        self.should_stop = True
