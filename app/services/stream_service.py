import cv2
import numpy as np
from ..models.model_registry import get_model
from ..utils.logger import logger


def _create_error_frame(message="视频流错误"):
    """生成一张包含错误信息的占位帧"""
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(frame, message, (50, 240),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
    return frame


def generate_stream(model_name="yolo", camera_index=0):

    cap = cv2.VideoCapture(camera_index)

    if not cap.isOpened():
        logger.error(f"无法打开摄像头 index={camera_index}")
        error_frame = _create_error_frame(f"无法打开摄像头 (index={camera_index})")
        _, buffer = cv2.imencode('.jpg', error_frame)
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            buffer.tobytes() +
            b'\r\n'
        )
        return

    try:
        model = get_model(model_name)
    except Exception as e:
        logger.error(f"视频流模型加载失败: {e}")
        cap.release()
        error_frame = _create_error_frame(f"模型加载失败: {model_name}")
        _, buffer = cv2.imencode('.jpg', error_frame)
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            buffer.tobytes() +
            b'\r\n'
        )
        return

    logger.info(f"视频流启动 camera={camera_index} model={model_name}")

    while True:
        success, frame = cap.read()
        if not success:
            break

        try:
            results = model(frame)
            annotated = results[0].plot()
        except Exception as e:
            logger.error(f"视频流推理失败: {e}")
            cv2.putText(frame, f"推理失败", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            annotated = frame

        _, buffer = cv2.imencode('.jpg', annotated)
        frame_bytes = buffer.tobytes()

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            frame_bytes +
            b'\r\n'
        )

    cap.release()
    logger.info("视频流结束")