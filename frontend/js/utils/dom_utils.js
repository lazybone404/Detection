// 文件：js/utils/dom_utils.js

export function setStatus(text) {
    document.getElementById("statusText").innerText = text;
}

export function fillSelect(id, data, placeholder = "") {

    const select = document.getElementById(id);
    select.innerHTML = "";

    if (placeholder) {
        const opt = document.createElement("option");
        opt.value = "";
        opt.innerText = placeholder;
        select.appendChild(opt);
    }

    data.forEach(item => {
        const opt = document.createElement("option");
        opt.value = item;
        opt.innerText = item;
        select.appendChild(opt);
    });
}

export function clearTable(id, text = "暂无数据") {
    document.getElementById(id).innerHTML =
        `<tr><td colspan="2" class="p-4 text-center text-gray-400">${text}</td></tr>`;
}

export function renderFileTable(id, files, getUrl) {

    const table = document.getElementById(id);
    table.innerHTML = "";

    files.forEach(f => {

        const url = getUrl(f);

        const tr = document.createElement("tr");

        tr.innerHTML = `
            <td class="p-2">${f.name}</td>
            <td class="p-2">
                <a href="${url}" target="_blank" class="text-blue-500 mr-2">预览</a>
                <a href="${url}" download class="text-green-500">下载</a>
            </td>
        `;

        table.appendChild(tr);
    });
}