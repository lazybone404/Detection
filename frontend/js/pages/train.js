import { startTrain, stopTrain } from "../services/train_service.js";
import { showToast } from "../utils/ui_utils.js";
import { initSimpleChart } from "../utils/chart_utils.js";

let logTimer = null;
let liveChart = null;
let totalEpochs = 0;
let lossData = [];
let liveChartMode = 'advanced';  // 'advanced' | 'simple'

// ================= DOM 读取工具 =================

function val(id, def = "") {
    const v = document.getElementById(id)?.value;
    return v === "" ? def : v;
}

function num(id, def) {
    const v = document.getElementById(id)?.value;
    const n = Number(v);
    return isNaN(n) ? def : n;
}

function bool(id) {
    return document.getElementById(id)?.checked || false;
}

function setVal(id, v) {
    const el = document.getElementById(id);
    if (el) el.value = v;
}

// ================= 状态 UI =================

function setStatus(running) {
    const dot = document.getElementById("statusDot");
    const label = document.getElementById("statusLabel");
    const trainBtn = document.getElementById("trainBtn");
    const stopBtn = document.getElementById("stopBtn");

    if (running) {
        dot.className = "w-3 h-3 rounded-full bg-green-500 inline-block animate-pulse";
        label.textContent = "运行中";
        trainBtn.disabled = true;
        trainBtn.classList.add("opacity-50", "cursor-not-allowed");
        stopBtn.disabled = false;
        stopBtn.classList.remove("opacity-50", "cursor-not-allowed");
    } else {
        dot.className = "w-3 h-3 rounded-full bg-gray-400 inline-block";
        label.textContent = "空闲";
        trainBtn.disabled = false;
        trainBtn.classList.remove("opacity-50", "cursor-not-allowed");
        stopBtn.disabled = true;
        stopBtn.classList.add("opacity-50", "cursor-not-allowed");
    }
}

function setErrorStatus() {
    const dot = document.getElementById("statusDot");
    const label = document.getElementById("statusLabel");
    dot.className = "w-3 h-3 rounded-full bg-red-500 inline-block";
    label.textContent = "出错";

    const trainBtn = document.getElementById("trainBtn");
    const stopBtn = document.getElementById("stopBtn");
    trainBtn.disabled = false;
    trainBtn.classList.remove("opacity-50", "cursor-not-allowed");
    stopBtn.disabled = true;
    stopBtn.classList.add("opacity-50", "cursor-not-allowed");
}

function updateProgress(epoch, total) {
    const pct = total > 0 ? Math.round((epoch / total) * 100) : 0;
    document.getElementById("progressBar").style.width = pct + "%";
    document.getElementById("progressText").textContent = `${epoch} / ${total}`;
}

// ================= 实时图表 =================

const LIVE_CHART_COLOR = '#3b82f6';

function initLiveChart() {
    if (typeof echarts === 'undefined') {
        console.error('ECharts 未加载，图表功能不可用');
        return;
    }
    if (liveChart) liveChart.dispose();
    liveChart = echarts.init(document.getElementById("lossLiveChart"));
    liveChart.setOption({
        tooltip: {
            trigger: 'axis',
            valueFormatter: (val) => {
                if (val == null) return '-';
                return Number(val).toFixed(5);
            }
        },
        toolbox: {
            right: 10,
            top: 4,
            feature: {
                saveAsImage: { title: '保存', pixelRatio: 2 }
            }
        },
        grid: { left: 50, right: 30, top: 40, bottom: 55 },
        xAxis: {
            type: 'value',
            name: 'Epoch',
            minInterval: 1,
            splitLine: { show: false }
        },
        yAxis: {
            type: 'value',
            name: 'Loss',
            min: 0,
            splitLine: {
                lineStyle: { type: 'dashed', color: '#e5e7eb' }
            }
        },
        dataZoom: [{
            type: 'slider',
            start: 0,
            end: 100,
            height: 22,
            bottom: 30,
            borderColor: '#d1d5db',
            fillerColor: '#3b82f620',
            handleStyle: { color: '#3b82f6' }
        }],
        series: [{
            name: 'train_loss',
            type: 'line',
            smooth: true,
            symbol: 'circle',
            symbolSize: 5,
            lineStyle: { width: 2, color: LIVE_CHART_COLOR },
            itemStyle: { color: LIVE_CHART_COLOR },
            areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: LIVE_CHART_COLOR + '40' },
                    { offset: 1, color: LIVE_CHART_COLOR + '08' }
                ])
            },
            data: []
        }],
        graphic: {
            type: 'text',
            left: 'center',
            top: 'middle',
            style: { text: '等待训练开始...', fill: '#999', fontSize: 14 }
        }
    });
}

function rebuildLiveChartSimple() {
    if (typeof echarts === 'undefined') return;
    liveChart?.dispose();
    liveChart = echarts.init(document.getElementById("lossLiveChart"));
    if (!liveChart) return;
    initSimpleChart(liveChart, "训练 Loss 曲线", LIVE_CHART_COLOR);
    // 恢复数据
    if (lossData.length > 0) {
        liveChart.setOption({
            xAxis: { type: 'value', name: 'Epoch', minInterval: 1 },
            series: [{
                name: 'train_loss',
                type: 'line',
                smooth: true,
                symbol: 'circle',
                symbolSize: 5,
                lineStyle: { width: 2, color: LIVE_CHART_COLOR },
                itemStyle: { color: LIVE_CHART_COLOR },
                data: [...lossData]
            }],
            graphic: null
        });
    }
}

function rebuildLiveChartAdvanced() {
    if (typeof echarts === 'undefined') return;
    liveChart?.dispose();
    liveChart = echarts.init(document.getElementById("lossLiveChart"));
    if (!liveChart) return;
    initLiveChart();
    // 恢复数据
    lossData.forEach(([epoch, loss]) => {
        appendChartPointRestore(epoch, loss);
    });
}

function appendChartPointRestore(epoch, loss) {
    lossData.push([epoch, loss]);
    const losses = lossData.map(d => d[1]);
    const yMax = Math.max(...losses, 0.01) * 1.2;
    liveChart.setOption({
        yAxis: { max: yMax },
        series: [{ data: [...lossData] }],
        graphic: null,
        dataZoom: lossData.length > 10 ? [{
            start: Math.max(0, 100 - (10 / lossData.length) * 100),
            end: 100
        }] : [{ start: 0, end: 100 }]
    });
}

function appendChartPoint(epoch, loss) {
    if (!liveChart) return;
    lossData.push([epoch, loss]);

    // 动态 Y 轴范围
    const losses = lossData.map(d => d[1]);
    const yMax = Math.max(...losses, 0.01) * 1.2;

    liveChart.setOption({
        yAxis: { max: yMax },
        series: [{ data: [...lossData] }],
        graphic: lossData.length > 0 ? null : undefined,
        // dataZoom 跟进最新数据
        dataZoom: lossData.length > 10 ? [{
            start: Math.max(0, 100 - (10 / lossData.length) * 100),
            end: 100
        }] : [{ start: 0, end: 100 }]
    });
}

// ================= 预设方案 =================

const PRESETS = {
    quick: {
        epochs: 10, batch: 8, lr0: 0.01, modelName: "quick_test",
        warmup_epochs: 1, augment: false, mosaic: false, mixup: false
    },
    standard: {
        epochs: 100, batch: 16, lr0: 0.01, modelName: "exp",
        warmup_epochs: 3, augment: true, mosaic: false, mixup: false
    },
    fine: {
        epochs: 300, batch: 32, lr0: 0.005, modelName: "fine_tune",
        warmup_epochs: 5, augment: true, mosaic: true, mixup: true
    }
};

function applyPreset(name) {
    const p = PRESETS[name];
    if (!p) return;
    setVal("epochs", p.epochs);
    setVal("batch", p.batch);
    setVal("lr0", p.lr0);
    setVal("modelName", p.modelName);
    setVal("warmup_epochs", p.warmup_epochs);

    document.getElementById("augment").checked = p.augment !== false;
    document.getElementById("mosaic").checked = !!p.mosaic;
    document.getElementById("mixup").checked = !!p.mixup;

    // 高亮选中的预设按钮
    document.querySelectorAll(".preset-btn").forEach(b => {
        if (b.dataset.preset === name) {
            b.classList.add("ring-2", "ring-offset-1");
        } else {
            b.classList.remove("ring-2", "ring-offset-1");
        }
    });

    showToast(`已应用「${name === "quick" ? "快速测试" : name === "standard" ? "标准训练" : "精细训练"}」预设`, "info");
}

// ================= 模型来源切换 =================

function toggleModelSource() {
    const source = document.getElementById("modelSource").value;
    const uploadBox = document.getElementById("uploadModelBox");
    const sizeBox = document.getElementById("modelSizeBox");

    if (source === "upload") {
        uploadBox.classList.remove("hidden");
        sizeBox.classList.add("hidden");
    } else {
        uploadBox.classList.add("hidden");
        sizeBox.classList.remove("hidden");
    }
}

// ================= 开始训练 =================

document.getElementById("trainBtn").onclick = async () => {

    const config = {
        dataset_path: val("datasetPath"),
        model_name: val("modelName", "exp"),
        model_size: val("modelSize", "n"),

        epochs: num("epochs", 50),
        batch: num("batch", 16),
        imgsz: num("imgsz", 640),

        lr0: num("lr0", 0.01),
        momentum: num("momentum", 0.937),
        weight_decay: num("weight_decay", 0.0005),

        optimizer: val("optimizer", "SGD"),

        warmup_epochs: num("warmup_epochs", 3),
        warmup_momentum: num("warmup_momentum", 0.8),
        warmup_bias_lr: num("warmup_bias_lr", 0.1),

        hsv_h: num("hsv_h", 0.015),
        hsv_s: num("hsv_s", 0.7),
        hsv_v: num("hsv_v", 0.4),

        iou_t: num("iou_t", 0.5),
        cls_pw: num("cls_pw", 1.0),

        mosaic: bool("mosaic"),
        mixup: bool("mixup"),
        augment: bool("augment"),
        rect: bool("rect"),
        cache: bool("cache"),

        project: val("project", "runs")
    };

    if (!config.dataset_path) {
        showToast("请先选择数据集", "error");
        return;
    }

    try {
        // 重置图表
        lossData = [];
        totalEpochs = config.epochs;
        initLiveChart();
        updateProgress(0, totalEpochs);
        setStatus(true);

        document.getElementById("logBox").innerText = "发送训练请求...\n";

        const res = await startTrain(config);
        document.getElementById("logBox").innerText +=
            `训练已启动\nPID: ${res.pid}\ntask_id: ${res.task_id}\n`;
        showToast("训练已启动", "success");

        startLogPolling();

    } catch (e) {
        document.getElementById("logBox").innerText += "\n错误：" + e.message;
        setErrorStatus();
        showToast("训练启动失败: " + e.message, "error");
    }
};

// ================= 停止训练 =================

document.getElementById("stopBtn").onclick = async () => {

    document.getElementById("logBox").innerText += "\n正在停止训练...\n";

    try {
        await stopTrain();
        document.getElementById("logBox").innerText += "已停止训练\n";
        setStatus(false);
        showToast("训练已停止", "info");
    } catch (e) {
        document.getElementById("logBox").innerText += "停止失败：" + e.message + "\n";
        showToast("停止失败: " + e.message, "error");
    }

    if (logTimer) {
        clearInterval(logTimer);
        logTimer = null;
    }
};

// ================= 日志轮询 =================

function startLogPolling() {

    const logBox = document.getElementById("logBox");
    if (logTimer) clearInterval(logTimer);

    let pollFailures = 0;
    const MAX_POLL_FAILURES = 5;

    logTimer = setInterval(async () => {

        try {
            const res = await fetch("/api/train/logs");
            const json = await res.json();

            const logs = json.data || [];

            // 请求成功，重置失败计数
            pollFailures = 0;

            logs.forEach(item => {

                if (item.type === "start") {
                    totalEpochs = item.total_epochs || totalEpochs;
                    logBox.innerText += `\n${item.msg} (共 ${totalEpochs} 轮)\n`;
                }

                if (item.type === "epoch") {
                    const epoch = item.epoch || 0;
                    const loss = item.loss !== undefined ? item.loss : 0;
                    totalEpochs = item.total_epochs || totalEpochs;

                    appendChartPoint(epoch, loss);
                    updateProgress(epoch, totalEpochs);

                    logBox.innerText +=
                        `epoch=${epoch}/${totalEpochs} avg_loss=${loss.toFixed(5)}\n`;
                }

                if (item.type === "end") {
                    logBox.innerText += `\n${item.msg}\n`;
                    setStatus(false);
                    updateProgress(totalEpochs, totalEpochs);
                    showToast("训练完成！", "success");
                    clearInterval(logTimer);
                    logTimer = null;
                }

                if (item.type === "error") {
                    logBox.innerText += `\n错误：${item.msg}\n`;
                    setErrorStatus();
                    showToast("训练出错: " + item.msg, "error");
                    clearInterval(logTimer);
                    logTimer = null;
                }

                // 兼容旧的 batch 类型日志（占位）
                if (item.type === "batch") {
                    // 不显示，epoch 汇总已替代
                }
            });

            logBox.scrollTop = logBox.scrollHeight;

        } catch (e) {
            pollFailures++;
            console.error("log polling error:", e);

            // 连续失败达到阈值时通知用户并停止轮询
            if (pollFailures >= MAX_POLL_FAILURES) {
                clearInterval(logTimer);
                logTimer = null;
                logBox.innerText += `\n⚠️ 日志连接中断（连续 ${MAX_POLL_FAILURES} 次失败），训练可能仍在后台运行\n`;
                showToast("日志连接中断，请检查网络或刷新页面", "error");
            }
        }

    }, 3000);
}

// ================= 数据集加载 =================

async function loadDatasets() {

    const res = await fetch("/api/dataset/list");
    const json = await res.json();

    const raw = json.data || [];

    const list = Array.isArray(raw)
        ? raw
        : Object.values(raw || {});

    const select = document.getElementById("datasetSelect");
    select.innerHTML = `<option value="">请选择数据集</option>`;

    list.forEach(item => {
        const opt = document.createElement("option");
        opt.value = item.dataset_path;
        opt.innerText = item.name;
        select.appendChild(opt);
    });
}

// ================= 事件绑定 =================

document.getElementById("datasetSelect").onchange = (e) => {
    document.getElementById("datasetPath").value = e.target.value;
};

document.getElementById("modelSource").onchange = toggleModelSource;

document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
});

// ================= 窗口大小变化 =================

window.addEventListener("resize", () => {
    liveChart?.resize();
});

// ================= 初始化 =================

const lossModeToggle = document.getElementById("lossChartModeToggle");
lossModeToggle?.addEventListener("change", () => {
    liveChartMode = lossModeToggle.checked ? 'advanced' : 'simple';
    const labelSpan = lossModeToggle.nextElementSibling;
    if (labelSpan) labelSpan.textContent = liveChartMode === 'advanced' ? '高级' : '简洁';

    if (liveChartMode === 'simple') {
        rebuildLiveChartSimple();
    } else {
        rebuildLiveChartAdvanced();
    }
});

initLiveChart();
loadDatasets();
toggleModelSource();
