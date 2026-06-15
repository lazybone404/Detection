import {
    uploadDataset,
    listDatasets
} from "../services/dataset_service.js";
import { showToast } from "../utils/ui_utils.js";

const fileInput = document.getElementById("fileInput");
const uploadBtn = document.getElementById("uploadBtn");
const listBox = document.getElementById("listBox");

async function refreshList() {
    try {
        const res = await listDatasets();

        listBox.innerHTML = res.map(item => `
            <tr class="text-center">
                <td class="border p-2">${item.name}</td>
                <td class="border p-2">${item.id}</td>
                <td class="border p-2">${item.status}</td>
                <td class="border p-2">

                    <button onclick="deleteDataset('${item.id}')"
                        class="bg-red-500 text-white px-2 py-1 rounded mr-2">
                        删除
                    </button>

                    <button onclick="updateDataset('${item.id}')"
                        class="bg-yellow-500 text-white px-2 py-1 rounded">
                        标记完成
                    </button>

                </td>
            </tr>
        `).join("");
    } catch (e) {
        showToast("加载数据集列表失败: " + e.message, "error");
    }
}

// 上传
uploadBtn.onclick = async () => {
    const file = fileInput.files[0];
    if (!file) {
        showToast("请选择文件", "error");
        return;
    }

    try {
        await uploadDataset(file);
        showToast("上传成功", "success");
        await refreshList();
    } catch (e) {
        showToast("上传失败: " + e.message, "error");
    }
};

// 删除
window.deleteDataset = async (id) => {
    try {
        await fetch(`/api/dataset/${id}`, { method: "DELETE" });
        showToast("删除成功", "success");
        await refreshList();
    } catch (e) {
        showToast("删除失败: " + e.message, "error");
    }
};

// 更新
window.updateDataset = async (id) => {
    try {
        await fetch(`/api/dataset/${id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: "updated" })
        });
        showToast("更新成功", "success");
        await refreshList();
    } catch (e) {
        showToast("更新失败: " + e.message, "error");
    }
};

refreshList();