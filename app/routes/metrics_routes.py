from flask import Blueprint, request
from urllib.parse import unquote

from ..services.metrics_service import MetricsService
from ..utils.response import success
from ..utils.exceptions import BadRequestError
from ..utils.logger import logger

metrics_bp = Blueprint("metrics", __name__)

service = MetricsService()

@metrics_bp.route("/files", methods=["GET"])
def list_files():

    project = request.args.get("project")
    exp = request.args.get("exp")

    if not project or not exp:
        raise BadRequestError("project 和 exp 不能为空")

    logger.info(f"[FILES] project={project}, exp={exp}")

    result = service.list_files(project, exp)

    return success(result, "success")

@metrics_bp.route("/file", methods=["GET"])
def get_file():

    project = request.args.get("project")
    exp = request.args.get("exp")
    path = request.args.get("path")

    if not project or not exp or not path:
        raise BadRequestError("参数不完整")

    # URL解码（防止 %20 之类）
    path = unquote(path)

    logger.info(f"[FILE] project={project}, exp={exp}, path={path}")

    return service.get_file(project, exp, path)


# ================== metrics曲线 ==================
@metrics_bp.route("/metrics", methods=["GET"])
def get_metrics():

    project = request.args.get("project")
    exp = request.args.get("exp")

    if not project or not exp:
        raise BadRequestError("project 和 exp 不能为空")

    logger.info(f"[METRICS] project={project}, exp={exp}")

    result = service.get_metrics(project, exp)

    return success(result, "success")


# ================== project列表 ==================
@metrics_bp.route("/projects", methods=["GET"])
def list_projects():

    logger.info("[RUNS] list projects")

    result = service.list_projects()

    return success(result, "success")


# ================== exp列表 ==================
@metrics_bp.route("/experiments", methods=["GET"])
def list_experiments():

    project = request.args.get("project")

    if not project:
        raise BadRequestError("project不能为空")

    logger.info(f"[RUNS] project={project}")

    result = service.list_experiments(project)

    return success(result, "success")