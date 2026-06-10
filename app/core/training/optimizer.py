"""
优化器 & 学习率调度器构建器。

扩展点：
  - 通过注册表新增优化器/调度器类型
  - 优化器的参数分组策略可替换
  - 预热策略可独立替换
"""

import math
import torch
import torch.nn as nn
from typing import Union

from .config import OptimizerConfig, SchedulerConfig


# ═══════════════════════════════════════════════════════════════════════
# 注册表
# ═══════════════════════════════════════════════════════════════════════

OPTIMIZER_REGISTRY: dict[str, type] = {}
SCHEDULER_REGISTRY: dict[str, type] = {}


def register_optimizer(name: str):
    """装饰器：注册优化器构建函数"""
    def decorator(fn):
        OPTIMIZER_REGISTRY[name] = fn
        return fn
    return decorator


def register_scheduler(name: str):
    """装饰器：注册调度器构建函数"""
    def decorator(fn):
        SCHEDULER_REGISTRY[name] = fn
        return fn
    return decorator


# ═══════════════════════════════════════════════════════════════════════
# 参数分组 — 可替换
# ═══════════════════════════════════════════════════════════════════════

def _default_param_groups(model: nn.Module, lr0: float, weight_decay: float,
                          warmup_bias_lr: float = 0.1):
    """
    默认参数分组策略：
      - bias/norm weight：高 lr，无 weight_decay
      - 其他 weight：正常 lr，有 weight_decay

    扩展：替换此函数即可改变参数分组逻辑
    """
    pg_bias = []       # bias / norm weight — 高 lr，无 decay
    pg_weight = []     # 其他 weight — 正常 lr，有 decay
    pg_bn = []         # batch norm（特殊处理，无 decay）

    for name, param in model.named_parameters():
        if not param.requires_grad:
            continue
        if ".bias" in name:
            pg_bias.append(param)
        elif ".bn" in name or ".norm" in name:
            pg_bn.append(param)
        elif "bias" in name:
            pg_bias.append(param)
        else:
            pg_weight.append(param)

    param_groups = [
        {"params": pg_bias, "lr": lr0 * warmup_bias_lr, "weight_decay": 0.0},
        {"params": pg_bn, "lr": lr0, "weight_decay": 0.0},
        {"params": pg_weight, "lr": lr0, "weight_decay": weight_decay},
    ]

    # 过滤空组
    return [pg for pg in param_groups if pg["params"]]


# ═══════════════════════════════════════════════════════════════════════
# 优化器构建函数
# ═══════════════════════════════════════════════════════════════════════

@register_optimizer("SGD")
def _build_sgd(param_groups, lr0, momentum, weight_decay, nbs, batch):
    """SGD 优化器（带 Nesterov 动量）"""
    scaled_lr = lr0 * (batch / nbs)  # batch size 线性缩放
    for pg in param_groups:
        pg["lr"] = scaled_lr * (pg["lr"] / lr0)  # 各组保持相对比例
    return torch.optim.SGD(
        param_groups,
        lr=scaled_lr,
        momentum=momentum,
        weight_decay=weight_decay,
        nesterov=True,
    )


@register_optimizer("Adam")
def _build_adam(param_groups, lr0, momentum, weight_decay, nbs, batch):
    scaled_lr = lr0 * (batch / nbs)
    for pg in param_groups:
        pg["lr"] = scaled_lr * (pg["lr"] / lr0)
    return torch.optim.Adam(
        param_groups,
        lr=scaled_lr,
        betas=(momentum, 0.999),
        weight_decay=weight_decay,
    )


@register_optimizer("AdamW")
def _build_adamw(param_groups, lr0, momentum, weight_decay, nbs, batch):
    scaled_lr = lr0 * (batch / nbs)
    for pg in param_groups:
        pg["lr"] = scaled_lr * (pg["lr"] / lr0)
    return torch.optim.AdamW(
        param_groups,
        lr=scaled_lr,
        betas=(momentum, 0.999),
        weight_decay=weight_decay,
    )


# ═══════════════════════════════════════════════════════════════════════
# 调度器构建函数
# ═══════════════════════════════════════════════════════════════════════

@register_scheduler("cosine")
def _build_cosine(optimizer, lrf, epochs, **kwargs):
    """Cosine Annealing — 最终 lr = initial_lr * lrf"""
    return torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=epochs, eta_min=optimizer.param_groups[0]["lr"] * lrf
    )


@register_scheduler("linear")
def _build_linear(optimizer, lrf, epochs, **kwargs):
    """线性衰减"""
    return torch.optim.lr_scheduler.LinearLR(
        optimizer,
        start_factor=1.0,
        end_factor=lrf,
        total_iters=epochs,
    )


@register_scheduler("step")
def _build_step(optimizer, lrf, epochs, milestones=(60, 80), gamma=0.1, **kwargs):
    """阶梯衰减"""
    return torch.optim.lr_scheduler.MultiStepLR(
        optimizer, milestones=milestones, gamma=gamma
    )


@register_scheduler("plateau")
def _build_plateau(optimizer, lrf, epochs, **kwargs):
    """基于验证 loss 的衰减"""
    return torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=0.1, patience=10, min_lr=optimizer.param_groups[0]["lr"] * lrf
    )


# ═══════════════════════════════════════════════════════════════════════
# 预热调度器
# ═══════════════════════════════════════════════════════════════════════

class WarmupScheduler:
    """
    线性预热包装器。
    预热期间线性增加 lr（从 0 到 initial_lr），预热结束后交给实际 scheduler。
    """

    def __init__(self, optimizer, warmup_epochs, warmup_bias_lr,
                 warmup_momentum, momentum, epochs, scheduler_fn,
                 batches_per_epoch=1):
        self.optimizer = optimizer
        self.warmup_epochs = warmup_epochs
        self.warmup_bias_lr = warmup_bias_lr
        self.warmup_momentum = warmup_momentum
        self.momentum = momentum
        self.total_epochs = epochs
        self.batches_per_epoch = max(batches_per_epoch, 1)
        self.warmup_batches = warmup_epochs * self.batches_per_epoch
        self.current_batch = 0

        # 预热结束后使用的 scheduler
        self.scheduler = scheduler_fn(optimizer) if scheduler_fn else None

        # 记录各组初始 lr
        self.initial_lrs = [pg["lr"] for pg in optimizer.param_groups]
        self.initial_momentums = [
            pg.get("momentum", pg.get("betas", [0])[0])
            if "momentum" in pg else
            pg.get("betas", [0, 0])[0]
            for pg in optimizer.param_groups
        ]

    def step_batch(self):
        """每个 batch 调用一次"""
        self.current_batch += 1

        if self.current_batch <= self.warmup_batches:
            # 线性增长
            xi = [0, self.warmup_batches]
            for i, pg in enumerate(self.optimizer.param_groups):
                pg["lr"] = math.logspace(
                    math.log10(self.initial_lrs[i] * self.warmup_bias_lr),
                    math.log10(self.initial_lrs[i]),
                    self.warmup_batches + 1,
                )[min(self.current_batch, self.warmup_batches)]

                # 预热期间动量从 warmup_momentum 到 momentum
                if "momentum" in pg:
                    pg["momentum"] = self._interp(
                        self.warmup_momentum, self.momentum, self.current_batch, xi
                    )
                elif "betas" in pg and len(pg["betas"]) >= 1:
                    pg["betas"] = (
                        self._interp(self.warmup_momentum, self.momentum, self.current_batch, xi),
                        pg["betas"][1],
                    )

    def step_epoch(self, val_loss=None):
        """每个 epoch 调用一次 — 委托给实际 scheduler"""
        if self.scheduler is None:
            return

        if isinstance(self.scheduler, torch.optim.lr_scheduler.ReduceLROnPlateau):
            if val_loss is not None:
                self.scheduler.step(val_loss)
        else:
            self.scheduler.step()

    def get_last_lr(self) -> list:
        return [pg["lr"] for pg in self.optimizer.param_groups]

    @staticmethod
    def _interp(a, b, x, xi):
        if x <= xi[0]:
            return a
        if x >= xi[1]:
            return b
        return a + (b - a) * (x - xi[0]) / (xi[1] - xi[0])


# ═══════════════════════════════════════════════════════════════════════
# 构建器
# ═══════════════════════════════════════════════════════════════════════

class OptimizerBuilder:
    """优化器构建器"""

    @staticmethod
    def build(model, opt_cfg: OptimizerConfig, batch: int,
              param_group_fn=None) -> torch.optim.Optimizer:
        """
        构建优化器。

        Args:
            model: nn.Module
            opt_cfg: 优化器配置
            batch: 实际 batch size（用于 lr 缩放）
            param_group_fn: 自定义参数分组函数，签名 (model, lr0, wd, warmup_bias_lr)
        """
        build_fn = OPTIMIZER_REGISTRY.get(opt_cfg.optimizer)
        if build_fn is None:
            raise ValueError(
                f"未知优化器: {opt_cfg.optimizer}，可用: {list(OPTIMIZER_REGISTRY.keys())}"
            )

        pg_fn = param_group_fn or _default_param_groups
        groups = pg_fn(model, opt_cfg.lr0, opt_cfg.weight_decay, 0.1)

        return build_fn(
            param_groups=groups,
            lr0=opt_cfg.lr0,
            momentum=opt_cfg.momentum,
            weight_decay=opt_cfg.weight_decay,
            nbs=opt_cfg.nbs,
            batch=batch,
        )

    @staticmethod
    def list_optimizers() -> list:
        return list(OPTIMIZER_REGISTRY.keys())


class SchedulerBuilder:
    """学习率调度器构建器"""

    @staticmethod
    def build(optimizer, sched_cfg: SchedulerConfig, optimizer_cfg: OptimizerConfig,
              epochs: int, batches_per_epoch: int = 1,
              scheduler_type: str = None
              ) -> WarmupScheduler:
        """
        构建学习率调度器（含预热）。

        Args:
            optimizer: 优化器
            sched_cfg: 调度器配置
            optimizer_cfg: 优化器配置（用于 momentum 等）
            epochs: 总 epoch 数
            batches_per_epoch: 每 epoch 的 batch 数（用于 batch 级预热）
            scheduler_type: 覆盖配置中的 scheduler 类型
        """
        s_type = scheduler_type or ("cosine" if sched_cfg.cos_lr else sched_cfg.scheduler)
        build_fn = SCHEDULER_REGISTRY.get(s_type)
        if build_fn is None:
            raise ValueError(
                f"未知调度器: {s_type}，可用: {list(SCHEDULER_REGISTRY.keys())}"
            )

        def scheduler_fn(opt):
            if sched_cfg.cos_lr:
                return _build_cosine(opt, optimizer_cfg.lrf, epochs)
            return build_fn(
                opt,
                lrf=optimizer_cfg.lrf,
                epochs=epochs,
                milestones=sched_cfg.step_milestones,
                gamma=sched_cfg.step_gamma,
            )

        return WarmupScheduler(
            optimizer=optimizer,
            warmup_epochs=sched_cfg.warmup_epochs,
            warmup_bias_lr=sched_cfg.warmup_bias_lr,
            warmup_momentum=sched_cfg.warmup_momentum,
            momentum=optimizer_cfg.momentum,
            epochs=epochs,
            scheduler_fn=scheduler_fn,
            batches_per_epoch=batches_per_epoch,
        )

    @staticmethod
    def list_schedulers() -> list:
        return list(SCHEDULER_REGISTRY.keys())
