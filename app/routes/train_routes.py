from flask import Blueprint, request
from queue import Empty

from ..services.train_service import TrainService
from ..core.train_queue import log_queue
from ..utils.response import success
from ..utils.exceptions import BadRequestError
from ..utils.logger import logger

train_bp = Blueprint("train", __name__)

service = TrainService()


@train_bp.route('/train', methods=['POST'])
def start_training():

    data = request.get_json()

    if not data:
        raise BadRequestError("缺少请求体")

    result = service.start_training(data, log_queue)

    return success(result, "训练已启动")


@train_bp.route('/stop', methods=['POST'])
def stop_training():

    result = service.stop_training()

    return success(result, "训练已停止")


@train_bp.route('/logs', methods=['GET'])
def get_logs():

    logs = []

    while True:
        try:
            logs.append(log_queue.get_nowait())
        except Empty:
            break

    # 如果队列为空，从任务日志文件加载最新数据
    if not logs:
        status = service.get_status()
        if status.get("latest"):
            logs.append({"type": "latest", "latest": status["latest"]})

    return success(logs)


@train_bp.route('/status', methods=['GET'])
def get_status():
    return success(service.get_status())


@train_bp.route('/history', methods=['GET'])
def get_history():
    return success(service.list_history())