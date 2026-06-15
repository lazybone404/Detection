class BaseAPIException(Exception):
    """API 异常基类。

    internal=False 表示预期业务异常（日志仅记 message）；
    internal=True  表示非预期内部错误（日志额外输出 traceback）。
    """

    internal = False

    def __init__(self, message="error", code=400, error_code=1000):
        self.message = message
        self.code = code
        self.error_code = error_code
        super().__init__(message)


# ── 通用 ──────────────────────────────────────────────

class BadRequestError(BaseAPIException):
    def __init__(self, message="请求参数错误", error_code=1001):
        super().__init__(message, 400, error_code)


class NotFoundError(BaseAPIException):
    def __init__(self, message="资源不存在", error_code=1002):
        super().__init__(message, 404, error_code)


class ServerError(BaseAPIException):
    """内部错误——会记录完整 traceback。"""

    internal = True

    def __init__(self, message="服务器内部错误", error_code=1003):
        super().__init__(message, 500, error_code)


# ── 推理模块 ──────────────────────────────────────────

class InferenceError(BaseAPIException):
    internal = True

    def __init__(self, message="推理失败", error_code=2000):
        super().__init__(message, 500, error_code)


class ModelNotFoundError(NotFoundError):
    def __init__(self, message="模型不存在"):
        super().__init__(message, error_code=2001)


class DetectionError(InferenceError):
    """未检测到目标是正常业务结果，非系统内部错误，不记 traceback。"""

    internal = False

    def __init__(self, message="未检测到目标"):
        super().__init__(message, error_code=2002)


# ── 训练模块 ──────────────────────────────────────────

class TrainingError(BaseAPIException):
    internal = True

    def __init__(self, message="训练失败", error_code=3000):
        super().__init__(message, 500, error_code)


class TrainingRunningError(BadRequestError):
    def __init__(self, message="已有训练任务在运行"):
        super().__init__(message, error_code=3001)


# ── 数据集 ────────────────────────────────────────────

class DatasetError(BadRequestError):
    def __init__(self, message="数据集错误"):
        super().__init__(message, error_code=4000)