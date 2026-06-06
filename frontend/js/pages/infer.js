// frontend/js/pages/infer.js

import { runInference } from "../services/infer_service.js";

const fileInput = document.getElementById("fileInput");
const modelSelect = document.getElementById("modelSelect");
const heatmapCheck = document.getElementById("heatmapCheck");

const btn = document.getElementById("inferBtn");

const textResult = document.getElementById("textResult");
const imageResult = document.getElementById("imageResult");


btn.onclick = async () => {
    try {
        textResult.innerText = "推理中...";
        imageResult.src = "";

        const file = fileInput.files[0];
        const model = modelSelect.value;
        const heatmap = heatmapCheck.checked;

        if (!file) {
            textResult.innerText = "请先选择图片";
            return;
        }

        const res = await runInference(file, model, heatmap);
        const data = res.data || res;

        if (res instanceof Blob) {
            imageResult.src = URL.createObjectURL(res);
            textResult.innerText = "检测完成";
        }

        else {
            const resultText = data.result || "未知";

            const prob = data.probability !== undefined
                ? (data.probability * 100).toFixed(2) + "%"
                : "未知";

            textResult.innerText =
                `结果：${resultText}\n` +
                `置信度：${prob}\n\n` ;

            if (heatmap && data.heatmap) {
                imageResult.src = "data:image/png;base64," + data.heatmap;
            }

            console.log(data);
        }

    } catch (e) {
        textResult.innerText = "错误：" + e.message;
    }
};