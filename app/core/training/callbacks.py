"""
回调系统 — 事件驱动的训练过程扩展点。

扩展点：
  - 通过 register() 注册任意事件处理器
  - 可在 Trainer 中 trigger() 新事件名
  - 默认提供与现有 log_queue + TrainLogService 集成的回调工厂
"""

import json
import os
from collections import defaultdict
from typing import Callable, Any

EVENT_TRAIN_START = "on_train_start"
EVENT_BATCH_END = "on_batch_end"
EVENT_EPOCH_END = "on_epoch_end"
EVENT_VAL_END = "on_val_end"
EVENT_TRAIN_END = "on_train_end"
EVENT_CHECKPOINT = "on_checkpoint"
EVENT_ERROR = "on_error"


class CallbackManager:
    """
    事件注册/触发管理器。

    用法:
        cm = CallbackManager()
        cm.register("on_epoch_end", my_handler)
        cm.trigger("on_epoch_end", epoch=5, loss=0.123)
    """

    def __init__(self):
        self._callbacks: dict[str, list[Callable]] = defaultdict(list)

    def register(self, event: str, fn: Callable):
        """注册事件处理器"""
        self._callbacks[event].append(fn)

    def unregister(self, event: str, fn: Callable):
        """移除事件处理器"""
        if event in self._callbacks:
            self._callbacks[event] = [f for f in self._callbacks[event] if f is not fn]

    def trigger(self, event: str, *args, **kwargs):
        """触发事件 — 调用所有注册的处理器"""
        for fn in self._callbacks.get(event, []):
            try:
                fn(*args, **kwargs)
            except Exception:
                # 回调不应中断训练
                pass

    def clear(self):
        self._callbacks.clear()


def build_training_callbacks(log_queue, task_id: str,
                             train_log_service=None) -> CallbackManager:
    """
    构建与现有前端 + 日志系统集成的回调管理器。

    保持与 _train_process 原有 log_queue 消息格式完全兼容：
      {"type": "start",  "task_id": ..., "total_epochs": ...}
      {"type": "epoch",  "task_id": ..., "epoch": ..., "total_epochs": ..., "loss": ...}
      {"type": "end",    "task_id": ..., "msg": "训练完成"}
      {"type": "error",  "task_id": ..., "msg": "..."}
    """
    cm = CallbackManager()

    # 跨 batch 累计 loss 的闭包状态
    state = {"loss_sum": 0.0, "loss_count": 0, "current_epoch": -1, "total_epochs": 100}

    def _flush_epoch(epoch: int):
        """将当前 epoch 的平均 loss 发送到队列并持久化"""
        if state["loss_count"] == 0:
            return
        avg = state["loss_sum"] / max(state["loss_count"], 1)
        if train_log_service:
            try:
                train_log_service.write(task_id, int(epoch), avg)
            except Exception:
                pass
        log_queue.put({
            "type": "epoch",
            "task_id": task_id,
            "epoch": int(epoch) + 1,
            "total_epochs": state["total_epochs"],
            "loss": round(avg, 5),
        })
        state["loss_sum"] = 0.0
        state["loss_count"] = 0

    def on_train_start(trainer):
        state["total_epochs"] = trainer.config.epochs
        log_queue.put({
            "type": "start",
            "task_id": task_id,
            "total_epochs": trainer.config.epochs,
            "msg": "训练开始",
        })

    def on_batch_end(trainer, batch_idx: int, loss_items):
        """累积 loss"""
        try:
            if hasattr(loss_items, "tolist"):
                loss_val = sum(float(x) for x in loss_items.tolist())
            elif isinstance(loss_items, (list, tuple)):
                loss_val = sum(float(x) for x in loss_items)
            else:
                loss_val = float(loss_items)
        except Exception:
            loss_val = 0.0

        current_epoch = trainer.current_epoch

        # epoch 切换时 flush 上一个 epoch
        if state["current_epoch"] != -1 and current_epoch != state["current_epoch"]:
            _flush_epoch(state["current_epoch"])

        state["current_epoch"] = current_epoch
        state["loss_sum"] += loss_val
        state["loss_count"] += 1

    def on_epoch_end(trainer, epoch: int, val_metrics: dict):
        """epoch 结束 — flush + 记录验证指标"""
        _flush_epoch(epoch)
        # 附加验证指标到日志队列
        if val_metrics:
            log_queue.put({
                "type": "val_metrics",
                "task_id": task_id,
                "epoch": epoch + 1,
                "metrics": {
                    k: round(v, 5) if isinstance(v, float) else v
                    for k, v in val_metrics.items()
                    if isinstance(v, (int, float))
                },
            })

    def on_train_end(trainer):
        """训练完成"""
        if state["loss_count"] > 0:
            _flush_epoch(state["current_epoch"])
        if train_log_service:
            try:
                train_log_service.set_status(task_id, "completed")
            except Exception:
                pass
        log_queue.put({
            "type": "end",
            "task_id": task_id,
            "msg": "训练完成",
        })

    def on_error(trainer, error: Exception):
        """训练出错"""
        import traceback
        if train_log_service:
            try:
                train_log_service.set_status(task_id, "error")
            except Exception:
                pass
        log_queue.put({
            "type": "error",
            "task_id": task_id,
            "msg": str(error),
        })

    cm.register(EVENT_TRAIN_START, on_train_start)
    cm.register(EVENT_BATCH_END, on_batch_end)
    cm.register(EVENT_EPOCH_END, on_epoch_end)
    cm.register(EVENT_TRAIN_END, on_train_end)
    cm.register(EVENT_ERROR, on_error)

    return cm
