import { request } from "../utils/request.js";

//初始化
async function init() {
    await loadModels();
}

//加载模型列表
async function loadModels() {
    const list = await request("/api/model/list");

    const tbody = document.getElementById("modelTable");
    tbody.innerHTML = "";

    if (!Array.isArray(list)) {
        console.error("返回不是数组:", list);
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
}

//上传模型
document.getElementById("uploadBtn").onclick = async () => {
    const fileInput = document.getElementById("modelFile");
    const file = fileInput.files[0];

    const msg = document.getElementById("msg");

    if (!file) {
        msg.innerText = "请选择模型文件";
        return;
    }

    const formData = new FormData();
    formData.append("model", file);

    try {
        const res = await fetch("/api/model/upload", {
            method: "POST",
            body: formData
        });

        const json = await res.json();

        msg.innerText = "上传成功";

        await loadModels();
    } catch (e) {
        msg.innerText = "上传失败：" + e.message;
    }
};

//删除绑定
function bindDelete() {
    document.querySelectorAll(".deleteBtn").forEach(btn => {
        btn.onclick = async () => {
            const name = btn.dataset.name;

            await request("/api/model/delete", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ name })
            });

            await loadModels();
        };
    });
}

//刷新
document.getElementById("refreshBtn").onclick = loadModels;

init();