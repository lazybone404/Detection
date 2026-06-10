"""
Checkpoint 管理 — 保存/加载/清理训练状态。

扩展点：
  - Checkpoint 字段可扩展（只需在 save/load 中增删字段）
  - 清理策略可替换
"""

import os
import glob
import torch
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Checkpoint:
    """训练状态快照"""
    epoch: int
    model_state: dict
    optimizer_state: dict
    ema_state: Optional[dict] = None
    scaler_state: Optional[dict] = None
    scheduler_state: Optional[dict] = None
    config: Optional[dict] = None
    best_fitness: float = 0.0


class CheckpointManager:
    """
    管理 checkpoint 的保存、加载和清理。

    用法:
        cm = CheckpointManager("runs/train/exp/weights")
        cm.save(ckpt, epoch=50, fitness=0.85)
        best = cm.load_best()
        cm.cleanup(keep_best=3)
    """

    def __init__(self, save_dir: str):
        self.save_dir = save_dir
        os.makedirs(save_dir, exist_ok=True)
        self._best_fitness = 0.0

    def save(self, ckpt: Checkpoint, is_best: bool = False):
        """保存 checkpoint"""
        data = {
            "epoch": ckpt.epoch,
            "model_state": ckpt.model_state,
            "optimizer_state": ckpt.optimizer_state,
            "ema_state": ckpt.ema_state,
            "scaler_state": ckpt.scaler_state,
            "scheduler_state": ckpt.scheduler_state,
            "config": ckpt.config,
            "best_fitness": ckpt.best_fitness,
        }

        # 定期保存
        path = os.path.join(self.save_dir, f"epoch_{ckpt.epoch:04d}.pt")
        torch.save(data, path)

        # 只保存一个 latest
        latest_path = os.path.join(self.save_dir, "last.pt")
        torch.save(data, latest_path)

        # 最优模型单独存
        if is_best:
            best_path = os.path.join(self.save_dir, "best.pt")
            torch.save(data, best_path)
            self._best_fitness = ckpt.best_fitness

    def load(self, path: str) -> Optional[Checkpoint]:
        """从指定路径加载 checkpoint"""
        if not os.path.exists(path):
            return None

        data = torch.load(path, map_location="cpu", weights_only=False)

        return Checkpoint(
            epoch=data["epoch"],
            model_state=data["model_state"],
            optimizer_state=data.get("optimizer_state"),
            ema_state=data.get("ema_state"),
            scaler_state=data.get("scaler_state"),
            scheduler_state=data.get("scheduler_state"),
            config=data.get("config"),
            best_fitness=data.get("best_fitness", 0.0),
        )

    def load_best(self) -> Optional[Checkpoint]:
        """加载最优 checkpoint"""
        path = os.path.join(self.save_dir, "best.pt")
        return self.load(path)

    def load_last(self) -> Optional[Checkpoint]:
        """加载最近的 checkpoint"""
        path = os.path.join(self.save_dir, "last.pt")
        return self.load(path)

    def cleanup(self, keep_best: int = 3):
        """
        只保留 fitness 最高的 N 个 checkpoint + last.pt + best.pt。
        """
        # 收集所有 epoch checkpoint
        patterns = [os.path.join(self.save_dir, "epoch_*.pt")]
        epoch_files = []
        for p in patterns:
            epoch_files.extend(glob.glob(p))

        if len(epoch_files) <= keep_best:
            return

        # 加载 fitness 信息
        scored = []
        for f in epoch_files:
            try:
                data = torch.load(f, map_location="cpu", weights_only=False)
                scored.append((data.get("best_fitness", 0.0), f))
            except Exception:
                scored.append((0.0, f))

        # 保留最优 N 个
        scored.sort(key=lambda x: x[0], reverse=True)
        for _, f in scored[keep_best:]:
            try:
                os.remove(f)
            except OSError:
                pass
