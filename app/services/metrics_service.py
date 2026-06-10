import os
import pandas as pd
from flask import send_file

from ..config.settings import CONFIG
from ..utils.logger import logger
from ..utils.exceptions import BadRequestError


class MetricsService:

    @staticmethod
    def _validate_segment(name, label="参数"):
        """防止路径穿越"""
        if not name or ".." in name or "/" in name or "\\" in name:
            raise BadRequestError(f"{label}包含非法字符")
        return name

    #文件列表
    def list_files(self, project, exp):

        project = self._validate_segment(project, "project")
        exp = self._validate_segment(exp, "exp")

        base = os.path.join(CONFIG.RUNS_DIR, project, exp)

        if not os.path.exists(base):
            raise BadRequestError("路径不存在")

        files = []

        for root, _, filenames in os.walk(base):
            for f in filenames:
                full_path = os.path.join(root, f)

                # 相对路径（前端用）
                rel_path = os.path.relpath(full_path, base)

                files.append({
                    "name": f,
                    "path": rel_path.replace("\\", "/")
                })

        return sorted(files, key=lambda x: x["name"])

    #获取文件
    def get_file(self, project, exp, filepath):

        project = self._validate_segment(project, "project")
        exp = self._validate_segment(exp, "exp")

        if not filepath:
            raise BadRequestError("参数不完整")

        if ".." in filepath or filepath.startswith("/"):
            raise BadRequestError("非法路径")

        base = os.path.join(CONFIG.RUNS_DIR, project, exp)
        full_path = os.path.join(base, filepath)

        if not os.path.exists(full_path):
            raise BadRequestError("文件不存在")

        return send_file(full_path)


    #项目列表
    def list_projects(self):

        base = CONFIG.RUNS_DIR

        if not os.path.exists(base):
            return []

        projects = []

        for name in os.listdir(base):
            path = os.path.join(base, name)

            if os.path.isdir(path):
                projects.append(name)

        return sorted(projects)

    #实验列表
    def list_experiments(self, project):

        project = self._validate_segment(project, "project")

        base = os.path.join(CONFIG.RUNS_DIR, project)

        if not os.path.exists(base):
            return []

        exps = []

        for name in os.listdir(base):
            path = os.path.join(base, name)

            if os.path.isdir(path):
                exps.append(name)

        return sorted(exps)

    #指标读取
    def get_metrics(self, project: str, exp: str):

        project = self._validate_segment(project, "project")
        exp = self._validate_segment(exp, "exp")

        csv_path = os.path.join(
            CONFIG.RUNS_DIR,
            project,
            exp,
            "results.csv"
        )

        if not os.path.exists(csv_path):
            logger.error(f"metrics file not found: {csv_path}")
            raise BadRequestError("训练结果不存在")

        try:
            df = pd.read_csv(csv_path)
        except Exception as e:
            logger.exception(e)
            raise BadRequestError("读取训练结果失败")

        return {
            "epoch": self._safe(df, "epoch"),

            "train_box_loss": self._safe(df, "train/box_loss"),
            "train_cls_loss": self._safe(df, "train/cls_loss"),
            "train_dfl_loss": self._safe(df, "train/dfl_loss"),

            "val_box_loss": self._safe(df, "val/box_loss"),
            "val_cls_loss": self._safe(df, "val/cls_loss"),
            "val_dfl_loss": self._safe(df, "val/dfl_loss"),

            "precision": self._safe(df, "metrics/precision(B)"),
            "recall": self._safe(df, "metrics/recall(B)"),
            "map50": self._safe(df, "metrics/mAP50(B)"),
            "map5095": self._safe(df, "metrics/mAP50-95(B)")
        }

    #安全读取
    def _safe(self, df, col):

        if col not in df.columns:
            return []

        return df[col].fillna(0).tolist()