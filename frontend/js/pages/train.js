import { startTrain, stopTrain } from "../services/train_service.js";

let logTimer = null;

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

// 开始训练
document.getElementById("trainBtn").onclick = async () => {

    const logBox = document.getElementById("logBox");
    logBox.innerText = "发送训练请求...\n";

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
        logBox.innerText += "\n请先选择数据集\n";
        return;
    }

    try {
        const res = await startTrain(config);

        logBox.innerText += "\n训练已启动\nPID: " + res.pid + "\n";

        startLogPolling();

    } catch (e) {
        logBox.innerText += "\n错误：" + e.message;
    }
};

// 停止训练
document.getElementById("stopBtn").onclick = async () => {

    await stopTrain();

    const logBox = document.getElementById("logBox");
    logBox.innerText += "\n已停止训练\n";

    if (logTimer) {
        clearInterval(logTimer);
        logTimer = null;
    }
};

// 日志轮询
function startLogPolling() {

    const logBox = document.getElementById("logBox");

    if (logTimer) clearInterval(logTimer);

    logTimer = setInterval(async () => {

        try {
            const res = await fetch("/api/train/logs");
            const json = await res.json();

            const logs = json.data || [];

            logs.forEach(item => {

                if (item.type === "start") {
                    logBox.innerText += "\n训练开始\n";
                }

                if (item.type === "batch") {
                    logBox.innerText +=
                        `epoch=${item.epoch} batch=${item.batch} loss=${JSON.stringify(item.loss)}\n`;
                }

                if (item.type === "end") {
                    logBox.innerText += "\n训练结束\n";
                    clearInterval(logTimer);
                    logTimer = null;
                }

                if (item.type === "error") {
                    logBox.innerText += `\n错误：${item.msg}\n`;
                    clearInterval(logTimer);
                    logTimer = null;
                }
            });

            logBox.scrollTop = logBox.scrollHeight;

        } catch (e) {
            console.error("log polling error:", e);
        }

    }, 3000);
}

// 数据集加载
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

document.getElementById("datasetSelect").onchange = (e) => {
    document.getElementById("datasetPath").value = e.target.value;
};

loadDatasets();