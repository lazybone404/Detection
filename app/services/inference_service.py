import io
import base64
import torch
from PIL import Image

from ..utils.logger import logger
from ..utils.exceptions import BadRequestError, InferenceError
from ..models.model_registry import get_model
from ..utils.image_utils import preprocess_image
from ..utils.gradcam import generate_gradcam_heatmap, overlay_heatmap_on_image
from ..config.settings import CONFIG



class InferenceService:

    def __init__(self, custom_yolo_models=None):
        self.custom_yolo_models = custom_yolo_models or {}
        self.device = CONFIG.DEVICE

    # 主入口
    def handle_request(self, file, model_name, heatmap=False):
        if not file:
            raise BadRequestError("未提供图片")

        try:
            image = Image.open(file.stream).convert("RGB")
        except Exception:
            raise BadRequestError("图片格式错误")

        logger.info(f"推理请求: model={model_name}, heatmap={heatmap}")

        if model_name in ["pneumonia", "brain_tumor", "kidney"]:
            return self._handle_classification(image, model_name, heatmap)

        elif model_name.startswith("yolo") or model_name in self.custom_yolo_models:
            return self._handle_detection(image, model_name)

        else:
            raise BadRequestError("无效模型名称")

    # 分类任务
    def _handle_classification(self, image, model_name, heatmap):
        model = get_model(model_name).to(self.device)
        image_tensor = preprocess_image(image).to(self.device)

        try:
            with torch.no_grad():
                output = model(image_tensor)
        except Exception as e:
            logger.exception(e)
            raise InferenceError("模型推理失败")

        if model_name == "pneumonia":
            return self._pneumonia_logic(model, output, image, image_tensor, heatmap)

        return self._multi_class_logic(model, output, image, image_tensor, model_name, heatmap)

    # 肺炎（二分类）
    def _pneumonia_logic(self, model, output, image, image_tensor, heatmap):
        probability = torch.sigmoid(output).item()
        result = "肺炎" if probability > 0.5 else "正常"

        response = {
            "result": result,
            "probability": float(probability)
        }

        if heatmap:
            response["heatmap"] = self._generate_heatmap(model, image_tensor, image, 0)

        return response

    # 多分类
    def _multi_class_logic(self, model, output, image, image_tensor, model_name, heatmap):
        labels = {
            "brain_tumor": {0: "神经胶质瘤", 1: "脑膜瘤", 2: "无肿瘤", 3: "垂体腺瘤"},
            "kidney": {0: "囊肿", 1: "正常", 2: "结石", 3: "肿瘤"}
        }

        prediction = torch.argmax(output, dim=1).item()
        result = labels.get(model_name, {}).get(prediction, "未知类型")

        response = {"result": result}

        if heatmap:
            response["heatmap"] = self._generate_heatmap(
                model, image_tensor, image, prediction
            )

        return response

    # YOLO检测
    def _handle_detection(self, image, model_name):

        model = self._get_yolo_model(model_name)

        try:
            results = model(image)
        except Exception as e:
            logger.exception(e)
            raise InferenceError("YOLO推理失败")

        boxes = results[0].boxes.data.cpu().numpy()

        if boxes.shape[0] == 0:
            raise InferenceError("未检测到目标")

        annotated_image = results[0].plot()

        return self._image_to_bytes(annotated_image)

    # 获取YOLO模型
    def _get_yolo_model(self, model_name):
        if model_name in self.custom_yolo_models:
            return self.custom_yolo_models[model_name]

        return get_model(model_name)

    # GradCAM
    def _generate_heatmap(self, model, image_tensor, image, target_class):
        target_layer = self._get_target_layer(model)

        heatmap = generate_gradcam_heatmap(
            model,
            image_tensor,
            target_class=target_class,
            target_layer=target_layer
        )

        overlay = overlay_heatmap_on_image(heatmap, image)
        return self._encode_image(overlay)

    # 自动获取target layer（更通用）
    def _get_target_layer(self, model):
        if hasattr(model, "layer4"):
            return model.layer4
        raise InferenceError("模型不支持GradCAM")

    # 工具方法
    def _encode_image(self, img_array):
        buffer = io.BytesIO()
        Image.fromarray(img_array).save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def _image_to_bytes(self, img_array):
        buffer = io.BytesIO()
        Image.fromarray(img_array).save(buffer, format="PNG")
        buffer.seek(0)
        return buffer