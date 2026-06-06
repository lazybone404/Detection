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

            document.getElementById("expCount").innerText = exps.length;

// 假设取最后一个exp作为示例
const last = results[results.length - 1];

document.getElementById("mapValue").innerText =
    last.map50?.slice(-1)[0]?.toFixed(3) || "-";

document.getElementById("precisionValue").innerText =
    Math.max(...(last.precision || [0])).toFixed(3);

document.getElementById("recallValue").innerText =
    Math.max(...(last.recall || [0])).toFixed(3);

    } catch (err) {
        console.error(err);
        setStatus("加载失败");
    }


}


//文件加载
async function loadFilesHandler() {

    const project = getProject();
    const exp = document.getElementById("fileExpSelect")?.value;

    if (!project || !exp) {
        setStatus("请选择文件实验");
        return;
    }

    await loadFiles(project, exp);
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

    setStatus("已清空");
}


//自适应
window.onresize = () => {
    lossChart?.resize();
    prChart?.resize();
    mapChart?.resize();
};