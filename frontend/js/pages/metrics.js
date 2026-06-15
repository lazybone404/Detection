import {
    getProjects,
    getExperiments,
    getMetrics,
    getFiles,
    getFileUrl
} from "../services/metrics_service.js";

import {
    initSingleChart,
    initSimpleChart,
    buildSeries,
    updateChart,
    makeColorPalette,
    toggleChartMode
} from "../utils/chart_utils.js";

import {
    setStatus,
    fillSelect,
    clearTable,
    renderFileTable,
    fillCheckboxList,
    getCheckedValues
} from "../utils/dom_utils.js";

import {
    withLoading
} from "../utils/state_utils.js";

import { showToast } from "../utils/ui_utils.js";

let lossChart, prChart, mapChart;
// 每张图当前的模式 + 系列数据
let chartModes = { lossChart: 'advanced', prChart: 'advanced', mapChart: 'advanced' };
let chartSeriesCache = { lossChart: [], prChart: [], mapChart: [] };
let currentExpCount = 0;


// ================= 初始化 =================
// ES module defer 时 DOM 就绪，但 Tailwind CDN 的 CSS 生成是异步的，
// 直接 init ECharts 可能拿到 0×0 的容器 → Cannot read properties of undefined (reading 'get')
(async function init() {
    await new Promise(r => setTimeout(r, 100));  // 等 Tailwind CSS 注入完成
    initChart();
    await loadProjects();

    document.getElementById("refreshBtn")?.addEventListener("click", () =>
        withLoading(loadMetrics).catch(e => console.error(e))
    );
    document.getElementById("clearBtn")?.addEventListener("click", clearAll);
    document.getElementById("loadFilesBtn")?.addEventListener("click", () =>
        withLoading(loadFilesHandler).catch(e => console.error(e))
    );

    // 图表模式切换
    document.querySelectorAll(".chart-mode-toggle").forEach(toggle => {
        toggle.addEventListener("change", onModeToggle);
    });
})();


// ================= 图表模式切换 =================
function onModeToggle(e) {
    const chartName = e.target.dataset.chart;
    const mode = e.target.checked ? 'advanced' : 'simple';
    const labelSpan = e.target.nextElementSibling;
    labelSpan.textContent = mode === 'advanced' ? '高级' : '简洁';

    const chartMap = { lossChart, prChart, mapChart };
    const titleMap = { lossChart: 'Loss', prChart: 'Precision / Recall', mapChart: 'mAP' };
    const colorMap = { lossChart: '#3b82f6', prChart: '#10b981', mapChart: '#f59e0b' };

    const chart = chartMap[chartName];
    if (!chart) return;

    chartModes[chartName] = mode;
    const newChart = toggleChartMode(
        chart, mode,
        chartSeriesCache[chartName] || [],
        titleMap[chartName],
        colorMap[chartName],
        currentExpCount === 1
    );

    // 更新模块级引用（toggleChartMode 会销毁旧实例、创建新实例）
    if (chartName === 'lossChart') lossChart = newChart;
    else if (chartName === 'prChart') prChart = newChart;
    else if (chartName === 'mapChart') mapChart = newChart;
}


// ================= 初始化图表 =================
function initChart() {
    if (typeof echarts === 'undefined') {
        console.error('ECharts 未加载，图表功能不可用');
        return;
    }

    lossChart?.dispose();
    prChart?.dispose();
    mapChart?.dispose();

    lossChart = echarts.init(document.getElementById("lossChart"));
    prChart = echarts.init(document.getElementById("prChart"));
    mapChart = echarts.init(document.getElementById("mapChart"));

    const configs = [
        { c: lossChart, t: "Loss", color: "#3b82f6" },
        { c: prChart, t: "Precision / Recall", color: "#10b981" },
        { c: mapChart, t: "mAP", color: "#f59e0b" }
    ];

    configs.forEach(({ c, t, color }) => {
        // 根据当前模式初始化
        const chartName = c === lossChart ? 'lossChart'
            : c === prChart ? 'prChart' : 'mapChart';
        const mode = chartModes[chartName] || 'advanced';
        if (mode === 'simple') {
            initSimpleChart(c, t, color);
        } else {
            initSingleChart(c, t, color);
        }
    });
}


// ================= project =================
async function loadProjects() {

    const data = await getProjects();
    fillSelect("projectSelect", data, "请选择project");
    document.getElementById("projectSelect").onchange = async () => {
        await loadExperiments();
        clearAll();
    };
}


// ================= experiments =================
async function loadExperiments() {

    const project = getProject();
    if (!project) return;

    const data = await getExperiments(project);
    fillCheckboxList("expCheckboxList", data);
    fillSelect("fileExpSelect", data); // 文件独立选择
}


// ================= 获取 project =================
function getProject() {
    return document.getElementById("projectSelect")?.value || "";
}


// ================= 获取图表 exp =================
function getSelectedExps() {
    return getCheckedValues("expCheckboxList");
}


// ================= 数值卡片更新 =================
function updateMetricCards(exps, results) {
    document.getElementById("expCount").innerText = exps.length;

    if (results.length === 0) return;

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

    if (!project) {
        setStatus("请先选择项目");
        showToast("请先选择项目", "info");
        return;
    }

    if (exps.length === 0) {
        setStatus("请至少勾选一个实验");
        showToast("请至少勾选一个实验", "info");
        return;
    }

    setStatus("加载中...");
    currentExpCount = exps.length;

    try {

        const results = await Promise.all(
            exps.map(e => getMetrics(project, e))
        );

        const { loss, pr, map } = buildSeries(exps, results);
        const epochData = results[0]?.epoch || [];

        // 按当前模式重新渲染（保留高级/简洁选择）
        const chartMap = { loss, pr, map };
        const chartInst = { loss: lossChart, pr: prChart, map: mapChart };
        const chartName = { loss: 'lossChart', pr: 'prChart', map: 'mapChart' };
        const titles = { loss: 'Loss', pr: 'Precision / Recall', map: 'mAP' };
        const colors = { loss: '#3b82f6', pr: '#10b981', map: '#f59e0b' };

        ['loss', 'pr', 'map'].forEach(key => {
            const seriesData = chartMap[key];
            chartSeriesCache[chartName[key]] = seriesData;

            if (chartModes[chartName[key]] === 'simple') {
                // 简洁模式：剥离 areaStyle
                const simpleSeries = seriesData.map(s => {
                    const cloned = { ...s };
                    delete cloned.areaStyle;
                    return cloned;
                });
                updateChart(chartInst[key], simpleSeries, epochData);
            } else {
                updateChart(chartInst[key], seriesData, epochData);
            }
        });

        setStatus(`已加载：${exps.join(", ")}`);
        updateMetricCards(exps, results);

        // 更新选中数量标签
        const badge = document.getElementById("expCountBadge");
        if (badge) badge.textContent = `已选 ${exps.length}`;

    } catch (err) {
        console.error(err);
        setStatus("加载失败");
        showToast("加载指标失败: " + err.message, "error");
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
        const rows = lines.slice(1, 6);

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
        console.error("CSV preview error:", e);
    }
}


// ================= 文件加载 =================
async function loadFilesHandler() {

    const project = getProject();
    const exp = document.getElementById("fileExpSelect")?.value;

    if (!project) {
        setStatus("请先选择项目");
        showToast("请先选择项目", "info");
        return;
    }
    if (!exp) {
        setStatus("请先选择文件实验");
        showToast("请先在下拉框中选择实验", "info");
        return;
    }

    await loadFiles(project, exp);
    await loadCSVPreview(project, exp);
}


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
        showToast("加载文件列表失败: " + err.message, "error");
    }
}


// ================= 清空 =================
function clearAll() {

    initChart();

    // 取消所有 checkbox
    document.querySelectorAll("#expCheckboxList .exp-checkbox").forEach(cb => {
        cb.checked = false;
    });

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

    const badge = document.getElementById("expCountBadge");
    if (badge) badge.textContent = "";

    document.getElementById("csvPreview").classList.add("hidden");

    // 重置缓存
    chartSeriesCache = { lossChart: [], prChart: [], mapChart: [] };
    currentExpCount = 0;

    setStatus("已清空");
}


// 自适应
window.addEventListener('resize', () => {
    lossChart?.resize();
    prChart?.resize();
    mapChart?.resize();
});
