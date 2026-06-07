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


/**
 * 填充 checkbox 列表（替代原生 select[multiple]）
 * @param {string} id - 容器元素 ID
 * @param {string[]} data - 选项列表
 */
export function fillCheckboxList(id, data) {

    const container = document.getElementById(id);
    container.innerHTML = "";

    if (!data || data.length === 0) {
        container.innerHTML =
            `<div class="text-gray-400 text-sm p-2">暂无实验</div>`;
        return;
    }

    data.forEach(item => {
        const label = document.createElement("label");
        label.className =
            "flex items-center gap-2 px-2 py-1 rounded hover:bg-gray-100 cursor-pointer text-sm";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.value = item;
        checkbox.className = "exp-checkbox rounded";

        const span = document.createElement("span");
        span.textContent = item;
        span.className = "select-none truncate";

        label.appendChild(checkbox);
        label.appendChild(span);
        container.appendChild(label);
    });
}

/**
 * 获取 checkbox 列表中所有选中值
 * @param {string} id - 容器元素 ID
 * @returns {string[]}
 */
export function getCheckedValues(id) {
    const container = document.getElementById(id);
    if (!container) return [];
    return Array.from(container.querySelectorAll(".exp-checkbox:checked"))
        .map(cb => cb.value);
}