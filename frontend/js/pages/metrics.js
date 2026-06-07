import {
    getProjects,
    getExperiments,
    getMetrics,
    getFiles,
    getFileUrl
} from "../services/metrics_service.js";

import {
    initSingleChart,
    buildSeries,
    updateChart
} from "../utils/chart_utils.js";

import {
    setStatus,
    fillSelect,
    clearTable,
    renderFileTable
} from "../utils/dom_utils.js";

import {
    withLoading
} from "../utils/state_utils.js";

let lossChart, prChart, mapChart;

// ================= 初始化 =================
window.onload = async () => {

    initChart();
    await loadProjects();

    const refreshBtn = document.getElementById("refreshBtn");
    const clearBtn = document.getElementById("clearBtn");
    const loadFilesBtn = document.getElementById("loadFilesBtn");

    refreshBtn?.addEventListener("click", () =>
        withLoading(loadMetrics)
    );

    clearBtn?.addEventListener("click", clearAll);

    loadFilesBtn?.addEventListener("click", loadFilesHandler);
};


// ================= 初始化图表 =================
function initChart() {

    lossChart?.dispose();
    prChart?.dispose();
    mapChart?.dispose();

    lossChart = echarts.init(document.getElementById("lossChart"));
    prChart = echarts.init(document.getElementById("prChart"));
    mapChart = echarts.init(document.getElementById("mapChart"));

    const charts = [
        { c: lossChart, t: "Loss" },
        { c: prChart, t: "Precision / Recall" },
        { c: mapChart, t: "mAP" }
    ];

    charts.forEach(({ c, t }) => {
        initSingleChart(c, t);
    });
}


// ================= project =================
async function loadProjects() {

    const data = await getProjects();

    fillSelect("projectSelect", data, "请选择project");

    const projectSelect = document.getElementById("projectSelect");

    projectSelect.onchange = async () => {
        await loadExperiments();
        clearAll();
    };
}


// ================= experiments =================
async function loadExperiments() {

    const project = getProject();
    if (!project) return;

    const data = await getExperiments(project);

    fillSelect("expSelect", data);
    fillSelect("fileExpSelect", data); // 文件独立选择
}


// ================= 获取 project =================
function getProject() {
    return document.getElementById("projectSelect")?.value || "";
}


// ================= 获取图表 exp =================
function getSelectedExps() {
    return Array.from(
        document.getElementById("expSelect")?.selectedOptions || []
    ).map(o => o.value);
}


// ================= 数值卡片更新 =================
function updateMetricCards(exps, results) {
    // 实验数
    document.getElementById("expCount").innerText = exps.length;

    if (results.length === 0) return;

    // 为每个实验构建摘要
    const mapLines = [];
    const precisionLines = [];
    const recallLines = [];

    let bestMap = "-";
    let bestPrecision = 0;
    let bestRecall = 0;

    results.forEach((data, i) => {
        const name = exps[i];

        const mapVal = data.map50?.slice(-1)[0];
        const precMax = Math.max(...(data.precision || [0]));
        const recMax = Math.max(...(data.recall || [0]));

        if (mapVal !== undefined && mapVal !== null) {
            mapLines.push(`${name}: ${mapVal.toFixed(3)}`);
            if (i === results.length - 1) bestMap = mapVal.toFixed(3);
        }
        if (precMax > bestPrecision) bestPrecision = precMax;
        if (recMax > bestRecall) bestRecall = recMax;

        precisionLines.push(`${name}: ${precMax.toFixed(3)}`);
        recallLines.push(`${name}: ${recMax.toFixed(3)}`);
    });

    document.getElementById("mapValue").innerText = bestMap;
    document.getElementById("mapValueDetail").innerText = mapLines.join("  |  ");

    document.getElementById("precisionValue").innerText = bestPrecision.toFixed(3);
    document.getElementById("precisionDetail").innerText = precisionLines.join("  |  ");

    document.getElementById("recallValue").innerText = bestRecall.toFixed(3);
    document.getElementById("recallDetail").innerText = recallLines.join("  |  ");
}


// ================= 图表加载 =================
async function loadMetrics() {

    const project = getProject();
    const exps = getSelectedExps();

    if (!project || exps.length === 0) {
        setStatus("请选择实验");
        return;
    }

    setStatus("加载中...");

    try {

        const results = await Promise.all(
            exps.map(e => getMetrics(project, e))
        );

        const { loss, pr, map } = buildSeries(exps, results);

        updateChart(lossChart, loss);
        updateChart(prChart, pr);
        updateChart(mapChart, map);

        setStatus(`已加载：${exps.join(", ")}`);

        // 更新多实验数值卡片
        updateMetricCards(exps, results);

    } catch (err) {
        console.error(err);
        setStatus("加载失败");
    }
}


// ================= CSV 预览 =================
async function loadCSVPreview(project, exp) {
    const csvDiv = document.getElementById("csvPreview");
    const csvTable = document.getElementById("csvPreviewTable");

    try {
        const url = getFileUrl(project, exp, "results.csv");
        const res = await fetch(url);
        if (!res.ok) {
            csvDiv.classList.add("hidden");
            return;
        }
        const text = await res.text();
        const lines = text.trim().split("\n");
        const header = lines[0].split(",");
        const rows = lines.slice(1, 6); // 前 5 行数据

        let html = "<thead class=\"bg-gray-100\"><tr>";
        header.forEach(h => {
            html += `<th class=\"p-1 border text-left\">${h.trim()}</th>`;
        });
        html += "</tr></thead><tbody>";

        rows.forEach(row => {
            const cols = row.split(",");
            html += "<tr>";
            cols.forEach(c => {
                html += `<td class=\"p-1 border\">${c.trim()}</td>`;
            });
            html += "</tr>";
        });
        html += "</tbody>";

        csvTable.innerHTML = html;
        csvDiv.classList.remove("hidden");
    } catch (e) {
        csvDiv.classList.add("hidden");
    }
}


// ================= 文件加载 =================
async function loadFilesHandler() {

    const project = getProject();
    const exp = document.getElementById("fileExpSelect")?.value;

    if (!project || !exp) {
        setStatus("请选择文件实验");
        return;
    }

    await loadFiles(project, exp);
    await loadCSVPreview(project, exp);
}


//文件
async function loadFiles(project, exp) {

    const tableId = "fileTable";

    try {

        const files = await getFiles(project, exp);

        if (!files || files.length === 0) {
            clearTable(tableId, "无文件");
            return;
        }

        renderFileTable(tableId, files, (f) =>
            getFileUrl(project, exp, f.path)
        );

    } catch (err) {
        console.error(err);
        clearTable(tableId, "加载失败");
    }
}


//清空
function clearAll() {

    initChart();

    document.getElementById("expSelect").selectedIndex = -1;
    document.getElementById("fileExpSelect").selectedIndex = -1;

    clearTable("fileTable");

    // 清空卡片
    document.getElementById("mapValue").innerText = "-";
    document.getElementById("mapValueDetail").innerText = "";
    document.getElementById("precisionValue").innerText = "-";
    document.getElementById("precisionDetail").innerText = "";
    document.getElementById("recallValue").innerText = "-";
    document.getElementById("recallDetail").innerText = "";
    document.getElementById("expCount").innerText = "0";

    // 隐藏 CSV 预览
    document.getElementById("csvPreview").classList.add("hidden");

    setStatus("已清空");
}


//自适应
window.onresize = () => {
    lossChart?.resize();
    prChart?.resize();
    mapChart?.resize();
};
