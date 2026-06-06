import cv2
from ..models.model_registry import get_model
from ..utils.logger import logger

def generate_stream():

    cap = cv2.VideoCapture(0)  # 摄像头

    model = get_model("yolo")  # 用你的注册模型

    if not cap.isOpened():
        raise RuntimeError("无法打开摄像头")

    logger.info("视频流启动")

    while True:
        success, frame = cap.read()
        if not success:
            break

        # YOLO 推理
        results = model(frame)
        annotated = results[0].plot()

        # 编码为 jpg
        _, buffer = cv2.imencode('.jpg', annotated)
        frame_bytes = buffer.tobytes()

        # MJPEG格式
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            frame_bytes +
            b'\r\n'
        )

    cap.release()
    logger.info("视频流结束")