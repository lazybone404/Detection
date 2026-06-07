// frontend/js/pages/infer.js

import { inferImage } from "../api/infer_api.js";
import { showToast, showLoading, hideLoading } from "../utils/ui_utils.js";

const fileInput = document.getElementById("fileInput");
const modelSelect = document.getElementById("modelSelect");
const heatmapCheck = document.getElementById("heatmapCheck");
const inferBtn = document.getElementById("inferBtn");

// 内置模型（始终可用）
const BUILTIN_MODELS = [
    { value: "yolo", label: "YOLO — 胸部检测" },
    { value: "yolo_brain", label: "YOLO — 脑部检测" },
    { value: "pneumonia", label: "ResNet — 肺炎分类" },
    { value: "brain_tumor", label: "ResNet — 脑肿瘤分类" },
    { value: "kidney", label: "ResNet — 肾脏分类" }
];

// ==================== 结果卡片 ====================

function hideAllCards() {
    ["textResultCard", "detectResultCard", "errorCard", "idleCard"].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.classList.add("hidden");
    });
}

function showIdle() {
    hideAllCards();
    document.getElementById("idleCard").classList.remove("hidden");
}

function showClassificationResult(text) {
    hideAllCards();
    document.getElementById("textResultContent").innerHTML = text;
    document.getElementById("textResultCard").classList.remove("hidden");
}

function showDetectionResult(imgBlob) {
    hideAllCards();
    const img = document.getElementById("imageResult");
    img.src = URL.createObjectURL(imgBlob);
    document.getElementById("detectResultCard").classList.remove("hidden");
}

function showError(msg) {
    hideAllCards();
    const card = document.getElementById("errorCard");
    card.textContent = "❌ " + msg;
    card.classList.remove("hidden");
}

// ==================== 模型列表加载 ====================

async function loadModelList() {
    try {
        const res = await fetch("/api/model/list");
        const json = await res.json();
        const customModels = json.data || [];

        modelSelect.innerHTML = "";

        // 内置模型分组
        const builtinGroup = document.createElement("optgroup");
        builtinGroup.label = "内置模型";
        BUILTIN_MODELS.forEach(m => {
            const opt = document.createElement("option");
            opt.value = m.value;
            opt.textContent = m.label;
            builtinGroup.appendChild(opt);
        });
        modelSelect.appendChild(builtinGroup);

        // 自定义模型分组
        if (Array.isArray(customModels) && customModels.length > 0) {
            const customGroup = document.createElement("optgroup");
            customGroup.label = "自定义模型";
            customModels.forEach(m => {
                const opt = document.createElement("option");
                opt.value = m.name;
                opt.textContent = m.name;
                customGroup.appendChild(opt);
            });
            modelSelect.appendChild(customGroup);
        }
    } catch (e) {
        // 降级：只加载内置模型
        modelSelect.innerHTML = "";
        BUILTIN_MODELS.forEach(m => {
            const opt = document.createElement("option");
            opt.value = m.value;
            opt.textContent = m.label;
            modelSelect.appendChild(opt);
        });
    }
}

// ==================== 图片预览 ====================

fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];
    const previewBox = document.getElementById("previewBox");
    const previewImage = document.getElementById("previewImage");

    if (!file) {
        previewBox.classList.add("hidden");
        return;
    }

    // 仅预览图片
    if (!file.type.startsWith("image/")) {
        previewBox.classList.add("hidden");
        showToast("请选择图片文件", "error");
        return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
        previewImage.src = e.target.result;
        previewBox.classList.remove("hidden");
    };
    reader.readAsDataURL(file);
});

// ==================== 推理 ====================

inferBtn.onclick = async () => {
    const file = fileInput.files[0];
    const model = modelSelect.value;
    const heatmap = heatmapCheck.checked;

    if (!file) {
        showToast("请先选择图片", "error");
        return;
    }

    if (!model) {
        showToast("请选择模型", "error");
        return;
    }

    // loading 状态
    showLoading(inferBtn, "推理中...");

    try {
        const res = await inferImage(file, model, heatmap);

        if (res instanceof Blob) {
            // YOLO 检测结果（图片 blob）
            showDetectionResult(res);
            showToast("检测完成", "success");
        } else {
            // 分类结果（已由 request.js 提取 data 字段）
            const resultText = res.result || res.data?.result || "未知";
            const prob = res.probability !== undefined
                ? (res.probability * 100).toFixed(2) + "%"
                : res.data?.probability !== undefined
                    ? (res.data.probability * 100).toFixed(2) + "%"
                    : null;

            let html = `<p class="text-lg font-bold">${resultText}</p>`;
            if (prob !== null) {
                html += `<p class="text-sm text-gray-600 mt-1">置信度：<span class="font-semibold">${prob}</span></p>`;
            }

            showClassificationResult(html);

            // 热力图
            const heatmapData = res.heatmap || res.data?.heatmap;
            if (heatmap && heatmapData) {
                const detectCard = document.getElementById("detectResultCard");
                const heatmapImg = document.getElementById("imageResult");
                heatmapImg.src = "data:image/png;base64," + heatmapData;
                // 修改标签为热力图
                const label = detectCard.querySelector("span");
                if (label) label.textContent = "🔥 热力图";
                detectCard.classList.remove("hidden");
            }

            showToast("推理完成", "success");
        }

        // 隐藏空闲占位
        document.getElementById("idleCard").classList.add("hidden");

    } catch (e) {
        showError(e.message);
        showToast("推理失败: " + e.message, "error");
    } finally {
        hideLoading(inferBtn, "开始推理");
    }
};

// ==================== 初始化 ====================

loadModelList();
showIdle();
