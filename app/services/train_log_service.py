import os
import json
import threading

from ..config.settings import CONFIG

LOG_DIR = os.path.join(CONFIG.RUNS_DIR, "train_logs")
_lock = threading.Lock()


class TrainLogService:

    @staticmethod
    def _log_path(task_id):
        return os.path.join(LOG_DIR, f"{task_id}.json")

    @staticmethod
    def write(task_id, epoch, loss, status="running"):

        data = {
            "epoch": epoch,
            "loss": float(loss) if loss is not None else 0,
            "status": status
        }

        with _lock:
            os.makedirs(LOG_DIR, exist_ok=True)
            with open(TrainLogService._log_path(task_id), "w", encoding="utf-8") as f:
                json.dump(data, f)

    @staticmethod
    def read(task_id):
        path = TrainLogService._log_path(task_id)
        if not os.path.exists(path):
            return {"epoch": 0, "loss": 0, "status": "unknown"}

        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def set_status(task_id, status):
        """更新训练任务状态（完成/错误/停止）"""
        path = TrainLogService._log_path(task_id)
        data = {"epoch": 0, "loss": 0, "status": status}

        with _lock:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                data["status"] = status

            os.makedirs(LOG_DIR, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)