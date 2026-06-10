import multiprocessing
import copy
import os
import time
import json
import yaml

from ultralytics import YOLO

from ..utils.logger import logger
from ..utils.exceptions import BadRequestError
from ..config.settings import CONFIG


ALLOWED_TRAIN_ARGS = {
    # 基础
    "epochs", "batch", "imgsz", "lr0", "momentum", "weight_decay",
    "optimizer", "workers",
    # 预热
    "warmup_epochs", "warmup_momentum", "warmup_bias_lr",
    # 增强
    "hsv_h", "hsv_s", "hsv_v",
    "mosaic", "mixup",
    "augment", "rect", "cache",
    # 项目
    "project", "name", "exist_ok",
    "iou", "cls",
    # 新增 — 自定义训练引擎
    "lrf", "cos_lr", "patience", "close_mosaic",
    "amp", "ema", "gradient_clip",
    "box_type", "cls_type", "box_weight", "cls_weight", "dfl_weight",
    "focal_gamma", "focal_alpha", "label_smoothing",
    "save_period",
}


HISTORY_DIR = os.path.join(CONFIG.RUNS_DIR, "train_logs")


class TrainService:

    def __init__(self):
        self.process = None
        self.task_id = None
        self.running = False
        self.stop_event: multiprocessing.Event | None = None

    def get_status(self):
        """返回当前训练状态"""
        status = {
            "running": self.running,
            "task_id": self.task_id,
            "pid": self.process.pid if self.process else None
        }

        # 附加最新日志
        if self.task_id:
            log_path = os.path.join(HISTORY_DIR, f"{self.task_id}.json")
            if os.path.exists(log_path):
                with open(log_path, "r", encoding="utf-8") as f:
                    status["latest"] = json.load(f)
            else:
                status["latest"] = {"epoch": 0, "loss": 0}
        else:
            status["latest"] = {"epoch": 0, "loss": 0}

        return status

    def list_history(self):
        """返回历史训练任务列表"""
        if not os.path.exists(HISTORY_DIR):
            return []

        tasks = []
        for fname in sorted(os.listdir(HISTORY_DIR), reverse=True):
            if fname.endswith(".json"):
                task_id = fname.replace(".json", "")
                path = os.path.join(HISTORY_DIR, fname)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    tasks.append({
                        "task_id": task_id,
                        "epoch": data.get("epoch", 0),
                        "loss": data.get("loss", 0),
                        "status": data.get("status", "unknown")
                    })
                except Exception:
                    tasks.append({
                        "task_id": task_id,
                        "epoch": 0,
                        "loss": 0,
                        "status": "error"
                    })
        return tasks

    # 启动训练
    def start_training(self, config, log_queue):

        if self.process and self.process.is_alive():
            raise BadRequestError("已有训练任务在运行")

        dataset_path = config.get("dataset_path")
        model_size = config.get("model_size", "n")

        if not dataset_path:
            raise BadRequestError("数据集路径为空")

        if not os.path.exists(dataset_path):
            raise BadRequestError("data.yaml 不存在")

        if model_size not in CONFIG.MODEL_PATHS:
            raise BadRequestError("模型大小无效")

        self._check_dataset(dataset_path)

        config.setdefault("model_name", "exp")
        config.setdefault("epochs", 100)
        config.setdefault("batch", 16)
        config.setdefault("imgsz", 640)

        project = config.get("project", "train")

        if not project or ".." in project or "/" in project or "\\" in project:
            project = "train"

        config["project"] = os.path.join(CONFIG.RUNS_DIR, project)

        # 生成 task_id 并持久化初始日志
        self.task_id = f"train_{int(time.time())}"
        config["task_id"] = self.task_id

        os.makedirs(HISTORY_DIR, exist_ok=True)
        log_path = os.path.join(HISTORY_DIR, f"{self.task_id}.json")
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump({"epoch": 0, "loss": 0, "status": "running"}, f)

        # 读取引擎选择，默认使用自定义引擎
        engine = config.get("engine", "custom")

        self.stop_event = multiprocessing.Event() if engine == "custom" else None

        target_fn = self._train_process_custom if engine == "custom" else self._train_process_legacy
        args = (copy.deepcopy(config), log_queue)
        if engine == "custom":
            args += (self.stop_event,)

        self.process = multiprocessing.Process(
            target=target_fn,
            args=args,
            daemon=True
        )

        self.process.start()
        self.running = True

        logger.info(f"训练进程启动 PID={self.process.pid} task_id={self.task_id}")

        return {
            "pid": self.process.pid,
            "task_id": self.task_id,
            "status": "running"
        }


    # 停止训练
    def stop_training(self):

        if self.process and self.process.is_alive():

            logger.warning(f"终止训练进程 task_id={self.task_id}")

            # 1. 发送优雅停止信号
            if self.stop_event:
                self.stop_event.set()

            # 2. 等待进程自行退出（最多 5 秒）
            self.process.join(timeout=5)

            # 3. 若仍未退出，强制终止
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(timeout=2)

            self.process = None
            self.running = False

            # 持久化停止状态
            if self.task_id:
                log_path = os.path.join(HISTORY_DIR, f"{self.task_id}.json")
                if os.path.exists(log_path):
                    with open(log_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    data["status"] = "stopped"
                    with open(log_path, "w", encoding="utf-8") as f:
                        json.dump(data, f)

            return {"status": "stopped", "task_id": self.task_id}

        raise BadRequestError("当前没有训练任务")


    # dataset校验
    def _check_dataset(self, dataset_path):

        with open(dataset_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        base_dir = os.path.dirname(dataset_path)

        def resolve(p):
            if os.path.isabs(p):
                return p
            return os.path.normpath(os.path.join(base_dir, p))

        train = data.get("train")
        val = data.get("val") or data.get("valid")

        if not train or not val:
            raise BadRequestError("data.yaml 缺少 train/val")

        train_path = resolve(train)
        val_path = resolve(val)

        if not train_path.endswith("images"):
            train_path = os.path.join(train_path, "images")

        if not val_path.endswith("images"):
            val_path = os.path.join(val_path, "images")

        if not os.path.exists(train_path):
            raise BadRequestError(f"数据集缺失: {train_path}")

        if not os.path.exists(val_path):
            raise BadRequestError(f"数据集缺失: {val_path}")

    # ── 训练进程（自定义引擎） ───────────────────────

    @staticmethod
    def _train_process_custom(config_dict, log_queue, stop_event=None):
        """
        训练子进程入口 — 使用自定义 YOLOTrainer。

        Args:
            config_dict: 配置字典（从 API 传入）
            log_queue: multiprocessing.Queue — 与主进程通信
            stop_event: multiprocessing.Event — 优雅停止信号
        """
        from ..core.training.config import TrainingConfig
        from ..core.training.trainer import YOLOTrainer

        task_id = config_dict.get("task_id", "unknown")

        try:
            model_size = config_dict.get("model_size", "n")
            model_path = CONFIG.MODEL_PATHS[model_size]

            logger.info(f"[TRAIN:CUSTOM] 启动自定义引擎 task_id={task_id} model={model_path}")

            # ── 构建配置对象 ──────────────────────────
            config = TrainingConfig.from_dict(config_dict)

            # 覆盖 project 路径
            config.project = config_dict.get("project",
                os.path.join(CONFIG.RUNS_DIR, "train"))

            # ── 构建训练器 ────────────────────────────
            trainer = YOLOTrainer(
                model_path=model_path,
                config=config,
                log_queue=log_queue,
                task_id=task_id,
            )

            # ── 优雅停止检测 ──────────────────────────
            if stop_event is not None:
                import threading
                def _watch_stop():
                    stop_event.wait()
                    trainer.stop()
                threading.Thread(target=_watch_stop, daemon=True).start()

            # ── 开始训练 ──────────────────────────────
            trainer.train()

        except Exception as e:
            logger.exception(f"[TRAIN:CUSTOM ERROR] {e}")
            from .train_log_service import TrainLogService
            try:
                TrainLogService.set_status(task_id, "error")
            except Exception:
                pass
            log_queue.put({
                "type": "error",
                "task_id": task_id,
                "msg": str(e)
            })


    # ── 训练进程（原有引擎 — ultralytics model.train()） ──

    @staticmethod
    def _train_process_legacy(config, log_queue):
        """
        训练子进程入口 — 使用 ultralytics 内置 model.train()。

        与之前完全相同的逻辑，作为后备方案保留。
        """
        task_id = config.get("task_id", "unknown")

        try:
            model_size = config.get("model_size", "n")
            dataset_path = config.get("dataset_path")

            model_path = CONFIG.MODEL_PATHS[model_size]

            model = YOLO(model_path)

            # 构建 ultralytics 风格参数
            args = {}
            for k, v in config.items():
                if k in ALLOWED_TRAIN_ARGS:
                    args[k] = v
            args["data"] = dataset_path
            args["device"] = CONFIG.DEVICE
            args["name"] = config.get("model_name", "exp")

            total_epochs = args.get("epochs", 100)

            logger.info(f"[TRAIN:LEGACY] 启动 ultralytics 引擎 task_id={task_id}")

            # 跨 batch 累计 loss 的状态容器
            state = {"loss_sum": 0.0, "loss_count": 0, "current_epoch": -1}

            def _flush_epoch(epoch, force=False):
                from .train_log_service import TrainLogService
                if state["loss_count"] == 0 and not force:
                    return
                avg = state["loss_sum"] / max(state["loss_count"], 1)
                try:
                    TrainLogService.write(task_id, int(epoch), avg)
                except Exception:
                    pass
                log_queue.put({
                    "type": "epoch",
                    "task_id": task_id,
                    "epoch": int(epoch) + 1,
                    "total_epochs": total_epochs,
                    "loss": round(avg, 5)
                })
                state["loss_sum"] = 0.0
                state["loss_count"] = 0

            def on_start(trainer):
                log_queue.put({
                    "type": "start",
                    "task_id": task_id,
                    "total_epochs": total_epochs,
                    "msg": "训练开始"
                })

            def on_batch_end(trainer):
                loss = getattr(trainer, "loss_items", None)
                epoch = getattr(trainer, "epoch", -1)
                epoch_int = int(epoch)

                if state["current_epoch"] != -1 and epoch_int != state["current_epoch"]:
                    _flush_epoch(state["current_epoch"])

                state["current_epoch"] = epoch_int

                try:
                    if hasattr(loss, "tolist"):
                        loss = loss.tolist()
                except Exception:
                    pass

                loss_val = (
                    float(loss[0]) if isinstance(loss, (list, tuple)) and len(loss) > 0
                    else float(loss) if loss else 0.0
                )
                state["loss_sum"] += loss_val
                state["loss_count"] += 1

            def on_epoch_end(trainer):
                epoch = int(getattr(trainer, "epoch", -1))
                _flush_epoch(epoch)

            def on_end(trainer):
                from .train_log_service import TrainLogService
                if state["loss_count"] > 0:
                    _flush_epoch(state["current_epoch"])
                try:
                    TrainLogService.set_status(task_id, "completed")
                except Exception:
                    pass
                log_queue.put({
                    "type": "end",
                    "task_id": task_id,
                    "msg": "训练完成"
                })

            model.add_callback("on_train_start", on_start)
            model.add_callback("on_train_batch_end", on_batch_end)
            model.add_callback("on_train_epoch_end", on_epoch_end)
            model.add_callback("on_train_end", on_end)

            model.train(**args)

        except Exception as e:
            logger.exception(f"[TRAIN:LEGACY ERROR] {e}")
            from .train_log_service import TrainLogService
            try:
                TrainLogService.set_status(task_id, "error")
            except Exception:
                pass
            log_queue.put({
                "type": "error",
                "task_id": task_id,
                "msg": str(e)
            })