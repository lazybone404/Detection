"""
自定义损失函数 — 可组合、可注册、可扩展。

扩展点：
  - 通过注册表注册新的 Box/Cls 损失类型
  - LossConfig 中的 box_type / cls_type 字符串决定使用哪个
  - 实现 BaseBoxLoss / BaseClsLoss 接口即可

用法：
  loss_fn = LossBuilder.build(config.loss, num_classes)
  total_loss, (box_loss, cls_loss, dfl_loss) = loss_fn(preds, targets, model)
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from .config import LossConfig


# ═══════════════════════════════════════════════════════════════════════
# 注册表
# ═══════════════════════════════════════════════════════════════════════

BOX_LOSS_REGISTRY: dict[str, type] = {}
CLS_LOSS_REGISTRY: dict[str, type] = {}


def register_box_loss(name: str):
    """装饰器：注册一种 Box Loss"""
    def decorator(cls):
        BOX_LOSS_REGISTRY[name] = cls
        return cls
    return decorator


def register_cls_loss(name: str):
    """装饰器：注册一种分类损失"""
    def decorator(cls):
        CLS_LOSS_REGISTRY[name] = cls
        return cls
    return decorator


# ═══════════════════════════════════════════════════════════════════════
# IoU 计算工具
# ═══════════════════════════════════════════════════════════════════════

def bbox_iou(box1, box2, xywh=True, iou_type="CIoU", eps=1e-7):
    """
    计算两组框之间的 IoU 矩阵。

    Args:
        box1: [N, 4] 或 [B, N, 4]
        box2: [M, 4] 或 [B, M, 4]
        xywh: box 格式是否 xywh（否则 xyxy）
        iou_type: "IoU" | "GIoU" | "DIoU" | "CIoU" | "SIoU"

    Returns:
        iou: [N, M] 或 [B, N, M]
    """
    if xywh:
        box1 = _xywh2xyxy(box1)
        box2 = _xywh2xyxy(box2)

    # 交集
    inter = _box_inter(box1, box2)
    area1 = _box_area(box1)
    area2 = _box_area(box2)
    union = area1.unsqueeze(-1) + area2.unsqueeze(-2) - inter + eps
    iou = inter / union

    if iou_type in ("GIoU", "DIoU", "CIoU", "SIoU"):
        cw = torch.max(box1[..., 2].unsqueeze(-1), box2[..., 2].unsqueeze(-2)) - \
             torch.min(box1[..., 0].unsqueeze(-1), box2[..., 0].unsqueeze(-2))
        ch = torch.max(box1[..., 3].unsqueeze(-1), box2[..., 3].unsqueeze(-2)) - \
             torch.min(box1[..., 1].unsqueeze(-1), box2[..., 1].unsqueeze(-2))

    if iou_type in ("DIoU", "CIoU", "SIoU"):
        c2 = cw.pow(2) + ch.pow(2) + eps
        # 中心距离
        rho2 = ((box1[..., 0].unsqueeze(-1) + box1[..., 2].unsqueeze(-1) -
                 box2[..., 0].unsqueeze(-2) - box2[..., 2].unsqueeze(-2)).pow(2) +
                (box1[..., 1].unsqueeze(-1) + box1[..., 3].unsqueeze(-1) -
                 box2[..., 1].unsqueeze(-2) - box2[..., 3].unsqueeze(-2)).pow(2)) * 0.25

    if iou_type == "GIoU":
        c_area = cw * ch + eps
        return iou - (c_area - union) / c_area

    if iou_type == "DIoU":
        return iou - rho2 / c2

    if iou_type == "CIoU":
        v = (4 / (math.pi ** 2)) * \
            ((torch.atan(box1[..., 2].unsqueeze(-1) / (box1[..., 3].unsqueeze(-1) + eps)) -
              torch.atan(box2[..., 2].unsqueeze(-2) / (box2[..., 3].unsqueeze(-2) + eps))) ** 2)
        with torch.no_grad():
            alpha = v / (v - iou + (1 + eps))
        return iou - (rho2 / c2 + v * alpha)

    if iou_type == "SIoU":
        # SIoU: 加入角度惩罚
        s_cw = (box1[..., 2].unsqueeze(-1) + box1[..., 0].unsqueeze(-1) -
                box2[..., 2].unsqueeze(-2) - box2[..., 0].unsqueeze(-2)) * 0.5
        s_ch = (box1[..., 3].unsqueeze(-1) + box1[..., 1].unsqueeze(-1) -
                box2[..., 3].unsqueeze(-2) - box2[..., 1].unsqueeze(-2)) * 0.5
        sigma = torch.pow(s_cw ** 2 + s_ch ** 2, 0.5)
        sin_alpha = s_ch / (sigma + eps)
        sin_alpha = torch.clamp(sin_alpha, -1, 1)
        sin_alpha_1 = torch.sin(torch.asin(sin_alpha) - math.pi / 2).abs()
        # 距离惩罚
        gamma = 2 - sin_alpha_1
        delta_x = (s_cw / (cw + eps)) ** 2
        delta_y = (s_ch / (ch + eps)) ** 2
        delta = (1 - torch.exp(-gamma * (delta_x + delta_y))).sum(-1).unsqueeze(-1)
        # 形状惩罚
        w1, h1 = box1[..., 2].unsqueeze(-1) - box1[..., 0].unsqueeze(-1), box1[..., 3].unsqueeze(-1) - box1[..., 1].unsqueeze(-1)
        w2, h2 = box2[..., 2].unsqueeze(-2) - box2[..., 0].unsqueeze(-2), box2[..., 3].unsqueeze(-2) - box2[..., 1].unsqueeze(-2)
        omega_w = (w1 - w2).abs() / (torch.max(w1, w2) + eps)
        omega_h = (h1 - h2).abs() / (torch.max(h1, h2) + eps)
        omega = (1 - torch.exp(-omega_w)) * 2 + (1 - torch.exp(-omega_h)) * 2
        return iou - (delta + omega) * 0.5

    return iou


def _xywh2xyxy(box):
    """[x, y, w, h] → [x1, y1, x2, y2]"""
    box = box.clone() if isinstance(box, torch.Tensor) else torch.tensor(box)
    box[..., 0], box[..., 2] = box[..., 0] - box[..., 2] / 2, box[..., 0] + box[..., 2] / 2
    box[..., 1], box[..., 3] = box[..., 1] - box[..., 3] / 2, box[..., 1] + box[..., 3] / 2
    return box


def _box_inter(box1, box2):
    """两框交集面积 — [..., N, 4] × [..., M, 4] → [..., N, M]"""
    lt = torch.max(box1[..., :2].unsqueeze(-2), box2[..., :2].unsqueeze(-3))
    rb = torch.min(box1[..., 2:].unsqueeze(-2), box2[..., 2:].unsqueeze(-3))
    wh = (rb - lt).clamp(min=0)
    return wh[..., 0] * wh[..., 1]


def _box_area(box):
    """框面积 [..., w] * [..., h]"""
    return (box[..., 2] - box[..., 0]) * (box[..., 3] - box[..., 1])


# ═══════════════════════════════════════════════════════════════════════
# 损失基类
# ═══════════════════════════════════════════════════════════════════════

class BaseBoxLoss(nn.Module):
    """Box Loss 基类"""
    def forward(self, pred_boxes, target_boxes, **kwargs) -> torch.Tensor:
        raise NotImplementedError


class BaseClsLoss(nn.Module):
    """Classification Loss 基类"""
    def forward(self, pred_cls, target_cls, **kwargs) -> torch.Tensor:
        raise NotImplementedError


# ═══════════════════════════════════════════════════════════════════════
# Box Loss 实现
# ═══════════════════════════════════════════════════════════════════════

@register_box_loss("CIoU")
class CIoUBoxLoss(BaseBoxLoss):
    def forward(self, pred_boxes, target_boxes, **kwargs):
        iou = bbox_iou(pred_boxes, target_boxes, xywh=True, iou_type="CIoU")
        return (1.0 - iou).mean()


@register_box_loss("GIoU")
class GIoUBoxLoss(BaseBoxLoss):
    def forward(self, pred_boxes, target_boxes, **kwargs):
        iou = bbox_iou(pred_boxes, target_boxes, xywh=True, iou_type="GIoU")
        return (1.0 - iou).mean()


@register_box_loss("DIoU")
class DIoUBoxLoss(BaseBoxLoss):
    def forward(self, pred_boxes, target_boxes, **kwargs):
        iou = bbox_iou(pred_boxes, target_boxes, xywh=True, iou_type="DIoU")
        return (1.0 - iou).mean()


@register_box_loss("SIoU")
class SIoUBoxLoss(BaseBoxLoss):
    def forward(self, pred_boxes, target_boxes, **kwargs):
        iou = bbox_iou(pred_boxes, target_boxes, xywh=True, iou_type="SIoU")
        return (1.0 - iou).mean()


# ═══════════════════════════════════════════════════════════════════════
# Classification Loss 实现
# ═══════════════════════════════════════════════════════════════════════

@register_cls_loss("BCE")
class BCEClsLoss(BaseClsLoss):
    def forward(self, pred_cls, target_cls, **kwargs):
        return F.binary_cross_entropy_with_logits(pred_cls, target_cls, reduction="mean")


@register_cls_loss("Focal")
class FocalClsLoss(BaseClsLoss):
    def __init__(self, gamma=1.5, alpha=0.25):
        super().__init__()
        self.gamma = gamma
        self.alpha = alpha

    def forward(self, pred_cls, target_cls, **kwargs):
        ce_loss = F.binary_cross_entropy_with_logits(pred_cls, target_cls, reduction="none")
        p_t = pred_cls.sigmoid()
        p_t = target_cls * p_t + (1 - target_cls) * (1 - p_t)
        modulating_factor = (1.0 - p_t) ** self.gamma
        alpha_weight = target_cls * self.alpha + (1 - target_cls) * (1 - self.alpha)
        return (modulating_factor * alpha_weight * ce_loss).mean()


# ═══════════════════════════════════════════════════════════════════════
# DFL Loss
# ═══════════════════════════════════════════════════════════════════════

class DFLLoss(nn.Module):
    """Distribution Focal Loss — 用于边界框分布的精细化"""

    def __init__(self, reg_max: int = 16):
        super().__init__()
        self.reg_max = reg_max

    def forward(self, pred_dfl, target_dfl, weight=None):
        """
        Args:
            pred_dfl: [N, reg_max * 4] 预测的分布
            target_dfl: [N, 4] 目标位置（小数）
            weight: [N, 4] 每个坐标的权重
        """
        pred_dfl = pred_dfl.view(-1, self.reg_max)
        target_dfl = target_dfl.view(-1, 1).expand(-1, self.reg_max).float()

        left = target_dfl.long()
        right = left + 1
        weight_dfl = target_dfl - left.float()

        left = left.clamp(0, self.reg_max - 1)
        right = right.clamp(0, self.reg_max - 1)

        loss_left = F.cross_entropy(pred_dfl, left.squeeze(-1), reduction="none")
        loss_right = F.cross_entropy(pred_dfl, right.squeeze(-1), reduction="none")

        loss = loss_left * (1 - weight_dfl.squeeze(-1)) + loss_right * weight_dfl.squeeze(-1)

        if weight is not None:
            loss = loss * weight.view(-1)

        return loss.mean()


# ═══════════════════════════════════════════════════════════════════════
# LossBuilder — 组装损失函数
# ═══════════════════════════════════════════════════════════════════════

class YOLOLoss(nn.Module):
    """
    可组合的 YOLO 损失函数。

    根据 LossConfig 选择 box/cls/dfl 的具体实现和权重。
    当前阶段使用 ultralytics DetectionModel 内置的 forward 来计算损失，
    同时暴露独立的损失组件供未来完全自定义使用。
    """

    def __init__(self, config: LossConfig, num_classes: int):
        super().__init__()
        self.config = config
        self.num_classes = num_classes

        # 初始化损失组件
        box_cls = BOX_LOSS_REGISTRY.get(config.box_type)
        cls_cls = CLS_LOSS_REGISTRY.get(config.cls_type)

        if box_cls is None:
            raise ValueError(f"未知 Box Loss: {config.box_type}，可用: {list(BOX_LOSS_REGISTRY.keys())}")
        if cls_cls is None:
            raise ValueError(f"未知 Cls Loss: {config.cls_type}，可用: {list(CLS_LOSS_REGISTRY.keys())}")

        self.box_loss_fn = box_cls()
        if config.cls_type == "Focal":
            self.cls_loss_fn = cls_cls(gamma=config.focal_gamma, alpha=config.focal_alpha)
        else:
            self.cls_loss_fn = cls_cls()

        self.dfl_loss_fn = DFLLoss()

        # 损失权重
        self.box_weight = config.box_weight
        self.cls_weight = config.cls_weight
        self.dfl_weight = config.dfl_weight

    def forward(self, preds, targets, model=None):
        """
        计算损失。

        当前阶段：委托给 model 内置的 forward 计算损失。
        后续可改为：从 preds 解码 → 分别计算 box/cls/dfl → 加权求和。

        Args:
            preds: 模型原始输出
            targets: 目标张量
            model: DetectionModel 实例（可选，用于使用内置 loss）

        Returns:
            (total_loss, loss_items_tensor)
            loss_items_tensor: [box_loss, cls_loss, dfl_loss]
        """
        if model is not None and hasattr(model, 'loss') and callable(model.loss):
            # 使用模型内置 loss（ultralytics 标准路径）
            loss, loss_items = model.loss(preds, targets)
            return loss, loss_items

        # 自定义损失路径（后续实现）
        # 从 preds 解码 → 匹配 targets → 计算各分量
        # box_loss = self.box_loss_fn(pred_boxes, target_boxes) * self.box_weight
        # cls_loss = self.cls_loss_fn(pred_cls, target_cls) * self.cls_weight
        # dfl_loss = self.dfl_loss_fn(pred_dfl, target_dfl) * self.dfl_weight
        # total = box_loss + cls_loss + dfl_loss
        # return total, torch.tensor([box_loss, cls_loss, dfl_loss])

        raise RuntimeError("自定义损失路径尚未实现，请传入 model 参数使用内置损失")

    def get_loss_weights(self) -> dict:
        return {
            "box_weight": self.box_weight,
            "cls_weight": self.cls_weight,
            "dfl_weight": self.dfl_weight,
            "box_type": self.config.box_type,
            "cls_type": self.config.cls_type,
        }


class LossBuilder:
    """损失函数构建器"""

    @staticmethod
    def build(config: LossConfig, num_classes: int) -> YOLOLoss:
        return YOLOLoss(config, num_classes)

    @staticmethod
    def list_box_losses() -> list:
        return list(BOX_LOSS_REGISTRY.keys())

    @staticmethod
    def list_cls_losses() -> list:
        return list(CLS_LOSS_REGISTRY.keys())
