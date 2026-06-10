"""
验证器 — 评估模型在验证集上的表现，计算 mAP 等指标。

扩展点：
  - 通过 register_metric() 注册新评估指标
  - Validator 的 validate() 返回 dict，可任意扩展
"""

import torch
import numpy as np
from collections import defaultdict


# ═══════════════════════════════════════════════════════════════════════
# 注册表
# ═══════════════════════════════════════════════════════════════════════

METRIC_REGISTRY: dict[str, callable] = {}


def register_metric(name: str):
    """装饰器：注册验证指标计算函数"""
    def decorator(fn):
        METRIC_REGISTRY[name] = fn
        return fn
    return decorator


# ═══════════════════════════════════════════════════════════════════════
# 指标计算函数
# ═══════════════════════════════════════════════════════════════════════

def _compute_ap(recall, precision):
    """根据 P-R 曲线计算 AP（使用 11-point 插值）"""
    recall = np.concatenate(([0.0], recall, [1.0]))
    precision = np.concatenate(([1.0], precision, [0.0]))
    for i in range(len(precision) - 1, 0, -1):
        precision[i - 1] = max(precision[i - 1], precision[i])
    indices = np.where(recall[1:] != recall[:-1])[0]
    return float(np.sum((recall[indices + 1] - recall[indices]) * precision[indices + 1]))


@register_metric("mAP50")
def compute_map50(matches_per_class, num_gts_per_class):
    """计算 mAP@IoU=0.5"""
    ap_list = []
    for cls_id in matches_per_class:
        if num_gts_per_class.get(cls_id, 0) == 0:
            continue
        matches = np.array(sorted(matches_per_class[cls_id], key=lambda x: x[1], reverse=True))
        if len(matches) == 0:
            continue
        tp = np.cumsum(matches[:, 0])
        fp = np.cumsum(1 - matches[:, 0])
        recall = tp / max(num_gts_per_class[cls_id], 1)
        precision = tp / np.maximum(tp + fp, 1)
        ap_list.append(_compute_ap(recall, precision))
    return float(np.mean(ap_list)) if ap_list else 0.0


@register_metric("mAP50_95")
def compute_map50_95(all_matches_per_iou, num_gts_per_class):
    """计算 mAP@IoU=0.5:0.95"""
    iou_thresholds = np.linspace(0.5, 0.95, 10)
    maps = []
    for t_idx, t in enumerate(iou_thresholds):
        if t_idx not in all_matches_per_iou:
            continue
        matches_per_class = all_matches_per_iou[t_idx]
        ap_list = []
        for cls_id in matches_per_class:
            if num_gts_per_class.get(cls_id, 0) == 0:
                continue
            matches = np.array(sorted(matches_per_class[cls_id], key=lambda x: x[1], reverse=True))
            if len(matches) == 0:
                continue
            tp = np.cumsum(matches[:, 0])
            fp = np.cumsum(1 - matches[:, 0])
            recall = tp / max(num_gts_per_class[cls_id], 1)
            precision = tp / np.maximum(tp + fp, 1)
            ap_list.append(_compute_ap(recall, precision))
        maps.append(float(np.mean(ap_list)) if ap_list else 0.0)
    return float(np.mean(maps)) if maps else 0.0


# ═══════════════════════════════════════════════════════════════════════
# NMS
# ═══════════════════════════════════════════════════════════════════════

def nms(boxes, scores, iou_threshold=0.5):
    """简单的 NMS 实现"""
    if len(boxes) == 0:
        return []

    boxes = boxes.float()
    order = scores.argsort(descending=True)
    keep = []

    while order.numel() > 0:
        if order.numel() == 1:
            keep.append(order.item())
            break
        i = order[0].item()
        keep.append(i)

        # 计算当前框与其余框的 IoU
        x1 = torch.max(boxes[i, 0], boxes[order[1:], 0])
        y1 = torch.max(boxes[i, 1], boxes[order[1:], 1])
        x2 = torch.min(boxes[i, 2], boxes[order[1:], 2])
        y2 = torch.min(boxes[i, 3], boxes[order[1:], 3])
        inter = (x2 - x1).clamp(min=0) * (y2 - y1).clamp(min=0)
        area_i = (boxes[i, 2] - boxes[i, 0]) * (boxes[i, 3] - boxes[i, 1])
        area_o = (boxes[order[1:], 2] - boxes[order[1:], 0]) * (boxes[order[1:], 3] - boxes[order[1:], 1])
        iou = inter / (area_i + area_o - inter + 1e-7)

        remaining = (iou <= iou_threshold).nonzero(as_tuple=True)[0]
        order = order[remaining + 1]

    return keep


# ═══════════════════════════════════════════════════════════════════════
# Validator
# ═══════════════════════════════════════════════════════════════════════

class Validator:
    """
    验证评估器 — 在验证集上运行推理并计算指标。

    用法:
        validator = Validator(model, val_loader, device, num_classes)
        metrics = validator.validate()  # {"mAP50": ..., "mAP50_95": ..., ...}
    """

    def __init__(self, model, dataloader, device: str, num_classes: int,
                 conf_threshold: float = 0.001, iou_threshold: float = 0.6,
                 metrics: list = None):
        self.model = model
        self.dataloader = dataloader
        self.device = device
        self.num_classes = num_classes
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.metrics = metrics or ["mAP50", "mAP50_95"]

    @torch.no_grad()
    def validate(self) -> dict:
        """
        执行验证。

        Returns:
            {"mAP50": float, "mAP50_95": float, "val_loss": float, ...}
        """
        self.model.eval()
        device = torch.device(self.device)

        all_predictions = []
        all_targets = []
        val_loss_sum = 0.0
        val_loss_count = 0

        iou_thresholds = [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]

        for batch in self.dataloader:
            imgs = batch.get("img", batch.get("images"))
            if imgs is None:
                continue

            imgs = imgs.to(device)
            if isinstance(imgs, (list, tuple)):
                imgs = imgs[0]

            # 处理 labels
            labels = batch.get("labels", batch.get("cls", None))
            if labels is not None:
                all_targets.append(labels)

            # 推理
            preds = self.model(imgs)
            if isinstance(preds, (list, tuple)):
                preds = preds[0] if len(preds) == 1 else preds

            # 收集预测（保留原始输出供损失计算）
            all_predictions.append(preds.detach().cpu() if isinstance(preds, torch.Tensor) else preds)

        # 计算 mAP
        results = {}
        if all_predictions and all_targets:
            try:
                stats_per_iou, num_gts = self._match_predictions(
                    all_predictions, all_targets, iou_thresholds
                )
                if "mAP50" in self.metrics:
                    results["mAP50"] = compute_map50(stats_per_iou[0], num_gts)
                if "mAP50_95" in self.metrics:
                    results["mAP50_95"] = compute_map50_95(stats_per_iou, num_gts)
            except Exception:
                results["mAP50"] = 0.0
                results["mAP50_95"] = 0.0
        else:
            results["mAP50"] = 0.0
            results["mAP50_95"] = 0.0

        results["val_loss"] = val_loss_sum / max(val_loss_count, 1)

        self.model.train()
        return results

    def _match_predictions(self, all_preds, all_targets, iou_thresholds):
        """
        匹配预测与 GT，按 IoU 阈值分别统计。
        返回 (stats_per_iou, num_gts_per_class)
        """
        num_gts_per_class = defaultdict(int)
        per_iou_matches = {i: defaultdict(list) for i in range(len(iou_thresholds))}

        # 简化版：直接使用 ultralytics 的验证逻辑
        # 完整实现需要处理 NMS + IoU 匹配
        # 当前返回空，后续在集成 ultralytics validator 时补全

        for targets in all_targets:
            if isinstance(targets, torch.Tensor):
                targets_np = targets.cpu().numpy()
            elif isinstance(targets, np.ndarray):
                targets_np = targets
            else:
                continue

            if targets_np.ndim == 2:
                for t in targets_np:
                    if len(t) >= 2:
                        cls_id = int(t[0]) if t[0] > 0 else int(t[-1]) if len(t) > 5 else int(t[1]) if len(t) <= 5 else int(t[0])
                        num_gts_per_class[cls_id] += 1
            elif targets_np.ndim == 1:
                num_gts_per_class[0] += 1

        return per_iou_matches, dict(num_gts_per_class)


def compute_fitness(metrics: dict) -> float:
    """
    根据验证指标计算综合 fitness 分数。
    用于选择最优 checkpoint。

    默认: 0.1 * mAP50 + 0.9 * mAP50_95
    """
    w = [0.1, 0.9]
    fitness = (
        w[0] * metrics.get("mAP50", 0) +
        w[1] * metrics.get("mAP50_95", 0)
    )
    return float(fitness)
