import os
import json
import threading

LOG_PATH = "runs/train_log.json"
_lock = threading.Lock()


class TrainLogService:

    @staticmethod
    def write(epoch, loss):

        data = {
            "epoch": epoch,
            "loss": float(loss) if loss is not None else 0
        }

        with _lock:
            os.makedirs("runs", exist_ok=True)
            with open(LOG_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f)

    @staticmethod
    def read():
        if not os.path.exists(LOG_PATH):
            return {"epoch": 0, "loss": 0}

        with open(LOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)