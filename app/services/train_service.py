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
    "epochs", "batch", "imgsz", "lr0", "momentum", "weight_decay",
    "optimizer", "workers",
    "warmup_epochs", "warmup_momentum", "warmup_bias_lr",
    "hsv_h", "hsv_s", "hsv_v",
    "mosaic", "mixup",
    "augment", "rect", "cache",
    "project", "name", "exist_ok",
    "iou", "cls"
}


HISTORY_DIR = os.path.join(CONFIG.RUNS_DIR, "train_logs")


class TrainService:

    def __init__(self):
        self.process = None
        self.task_id = None
        self.running = False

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
        self.running = True

        os.makedirs(HISTORY_DIR, exist_ok=True)
        log_path = os.path.join(HISTORY_DIR, f"{self.task_id}.json")
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump({"epoch": 0, "loss": 0, "status": "running"}, f)

        self.process = multiprocessing.Process(
            target=self._train_process,
            args=(copy.deepcopy(config), log_queue),
            daemon=True
        )

        self.process.start()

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

    # args构建
    @staticmethod
    def _build_train_args(config, dataset_path):

        args = {}

        for k, v in config.items():
            if k in ALLOWED_TRAIN_ARGS:
                args[k] = v

        args["data"] = dataset_path
        args["device"] = CONFIG.DEVICE
        args["name"] = config.get("model_name", "exp")

        return args


    # 训练进程
    @staticmethod
    def _train_process(config, log_queue):

        task_id = config.get("task_id", "unknown")

        try:
            model_size = config.get("model_size", "n")
            dataset_path = config.get("dataset_path")

            model_path = CONFIG.MODEL_PATHS[model_size]

            model = YOLO(model_path)

            train_args = TrainService._build_train_args(config, dataset_path)

            total_epochs = train_args.get("epochs", 100)

            # 跨 batch 累计 loss 的状态容器（闭包内可变）
            state = {"loss_sum": 0.0, "loss_count": 0, "current_epoch": -1}

            def _flush_epoch(epoch, force=False):
                """将当前 epoch 的平均 loss 发送到队列并持久化"""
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
                    "epoch": int(epoch) + 1,  # 前端展示用，0-based → 1-based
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

                # epoch 切换时发送上一 epoch 的平均 loss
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
                # 确保最后一个 epoch 也被发送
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

            model.train(**train_args)

        except Exception as e:
            logger.exception(f"[TRAIN ERROR] {e}")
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