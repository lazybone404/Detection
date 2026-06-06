import {
    getModels,
    runModelInference
} from "../services/model_use_service.js";

const modelSelect = document.getElementById("modelSelect");
const fileInput = document.getElementById("fileInput");
const heatmapCheck = document.getElementById("heatmapCheck");

const btn = document.getElementById("runBtn");

const textResult = document.getElementById("textResult");
const imageResult = document.getElementById("imageResult");


window.onload = async () => {
    try {
        await loadModels();
    } catch (e) {
        console.error(e);
        textResult.innerText = "加载模型失败：" + e.message;
    }
};


async function loadModels() {
    const models = await getModels();

    console.log("models =", models); // 调试用

    if (!models || models.length === 0) {
        modelSelect.innerHTML = `<option>暂无模型</option>`;
        return;
    }


    modelSelect.innerHTML = models.map(m => {

        const name = typeof m === "string" ? m : m.name;

        return `<option value="${name}">${name}</option>`;

    }).join("");
}

btn.onclick = async () => {

    try {
        textResult.innerText = "推理中...";
        imageResult.src = "";

        const file = fileInput.files[0];
        const model = modelSelect.value;
        const heatmap = heatmapCheck.checked;

        console.log("model =", model);
        if (!file) {
            alert("请选择图片");
            return;
        }

        const res = await runModelInference(file, model, heatmap);

        console.log("res =", res);


        if (res instanceof Blob) {
            imageResult.src = URL.createObjectURL(res);
            textResult.innerText = "检测完成";
            return;
        }


        textResult.innerText = JSON.stringify(res, null, 2);


        const heatmapBase64 =
            res?.data?.heatmap || res?.heatmap;

        if (heatmapBase64) {
            imageResult.src =
                "data:image/png;base64," + heatmapBase64;
        }

    } catch (e) {
        console.error(e);
        textResult.innerText = "错误：" + e.message;
    }
};