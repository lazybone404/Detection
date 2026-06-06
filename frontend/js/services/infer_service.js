// frontend/js/services/infer_service.js

import { inferImage } from "../api/infer_api.js";

export async function runInference(file, model, heatmap) {
    if (!file) {
        throw new Error("请选择图片");
    }

    return await inferImage(file, model, heatmap);
}