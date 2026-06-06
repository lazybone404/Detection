class BaseAPIException(Exception):
    def __init__(self, message="error", code=400, error_code=1000):
        self.message = message
        self.code = code
        self.error_code = error_code
        super().__init__(message)


#通用

class BadRequestError(BaseAPIException):
    def __init__(self, message="请求参数错误"):
        super().__init__(message, 400, 1001)


class NotFoundError(BaseAPIException):
    def __init__(self, message="资源不存在"):
        super().__init__(message, 404, 1002)


class ServerError(BaseAPIException):
    def __init__(self, message="服务器内部错误"):
        super().__init__(message, 500, 1003)


#推理模块

class InferenceError(BaseAPIException):
    def __init__(self, message="推理失败"):
        super().__init__(message, 500, 2000)


class ModelNotFoundError(NotFoundError):
    def __init__(self, message="模型不存在"):
        super().__init__(message)
        self.error_code = 2001


class DetectionError(InferenceError):
    def __init__(self, message="未检测到目标"):
        super().__init__(message)
        self.error_code = 2002


# 训练模块

class TrainingError(BaseAPIException):
    def __init__(self, message="训练失败"):
        super().__init__(message, 500, 3000)


class TrainingRunningError(BadRequestError):
    def __init__(self, message="已有训练任务在运行"):
        super().__init__(message)
        self.error_code = 3001


# 数据集

class DatasetError(BadRequestError):
    def __init__(self, message="数据集错误"):
        super().__init__(message)
        self.error_code = 4000