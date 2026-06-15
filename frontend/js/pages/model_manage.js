import { request } from "../utils/request.js";
import { showToast } from "../utils/ui_utils.js";

//初始化
async function init() {
    await loadModels();
}

//加载模型列表
async function loadModels() {
    try {
        const list = await request("/api/model/list");

        const tbody = document.getElementById("modelTable");
        tbody.innerHTML = "";

        if (!Array.isArray(list)) {
            tbody.innerHTML = `<tr><td colspan="3" class="p-4 text-center text-gray-400">数据格式异常</td></tr>`;
            return;
        }

        if (list.length === 0) {
            tbody.innerHTML = `<tr><td colspan="3" class="p-4 text-center text-gray-400">暂无模型</td></tr>`;
            return;
        }

        list.forEach(item => {
            const tr = document.createElement("tr");

            tr.innerHTML = `
                <td class="border p-2">${item.name}</td>
                <td class="border p-2">${item.path}</td>
                <td class="border p-2">
                    <button data-name="${item.name}" class="deleteBtn bg-red-500 text-white px-2 py-1 rounded">
                        删除
                    </button>
                </td>
            `;

            tbody.appendChild(tr);
        });

        bindDelete();
    } catch (e) {
        const tbody = document.getElementById("modelTable");
        tbody.innerHTML = `<tr><td colspan="3" class="p-4 text-center text-red-500">加载失败: ${e.message}</td></tr>`;
        showToast("加载模型列表失败: " + e.message, "error");
    }
}

//上传模型
document.getElementById("uploadBtn").onclick = async () => {
    const fileInput = document.getElementById("modelFile");
    const file = fileInput.files[0];

    if (!file) {
        showToast("请选择模型文件", "error");
        return;
    }

    const formData = new FormData();
    formData.append("model", file);

    try {
        await request("/api/model/upload", {
            method: "POST",
            body: formData
        });
        showToast("上传成功", "success");
        fileInput.value = "";
        await loadModels();
    } catch (e) {
        showToast("上传失败: " + e.message, "error");
    }
};

//删除绑定
function bindDelete() {
    document.querySelectorAll(".deleteBtn").forEach(btn => {
        btn.onclick = async () => {
            const name = btn.dataset.name;

            try {
                await request("/api/model/delete", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ name })
                });
                showToast("删除成功", "success");
                await loadModels();
            } catch (e) {
                showToast("删除失败: " + e.message, "error");
            }
        };
    });
}

//刷新
document.getElementById("refreshBtn").onclick = loadModels;

init();