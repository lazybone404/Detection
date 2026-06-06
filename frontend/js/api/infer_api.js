// frontend/js/api/infer_api.js

import { request } from "../utils/request.js";

export function inferImage(file, model, heatmap=false) {
    const formData = new FormData();
    formData.append("image", file);

    return request(
        `/api/infer/upload?model=${model}&heatmap=${heatmap}`,
        {
            method: "POST",
            body: formData
        }
    );
}