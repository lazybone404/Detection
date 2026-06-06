import {
    uploadDataset,
    listDatasets
} from "../services/dataset_service.js";

const fileInput = document.getElementById("fileInput");
const uploadBtn = document.getElementById("uploadBtn");
const listBox = document.getElementById("listBox");

async function refreshList() {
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
}

// 上传
uploadBtn.onclick = async () => {
    const file = fileInput.files[0];
    if (!file) return alert("请选择文件");

    await uploadDataset(file);
    await refreshList();
};

// 删除
window.deleteDataset = async (id) => {
    await fetch(`/api/dataset/${id}`, {
        method: "DELETE"
    });

    await refreshList();
};

// 更新
window.updateDataset = async (id) => {
    await fetch(`/api/dataset/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            status: "updated"
        })
    });

    await refreshList();
};

refreshList();