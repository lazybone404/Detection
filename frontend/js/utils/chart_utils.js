// 文件：js/utils/chart_utils.js

export function initSingleChart(chart, title) {

    chart.setOption({
        title: { text: title },
        tooltip: { trigger: "axis" },
        legend: { data: [] },

        grid: {
            left: 40,
            right: 20,
            top: 50,
            bottom: 30
        },

        xAxis: {
            type: "category",
            data: []
        },

        yAxis: {
            type: "value"
        },

        series: [],

        graphic: {
            type: "text",
            left: "center",
            top: "middle",
            style: {
                text: "请选择实验并点击加载",
                fill: "#999",
                fontSize: 14
            }
        }
    }, true); // ⭐关键：不合并，避免标题残留
}

// 构建曲线
export function buildSeries(exps, results) {

    const loss = [];
    const pr = [];
    const map = [];

    const xAxis = results[0]?.epoch || [];

    results.forEach((data, i) => {

        const name = exps[i];

        loss.push({
            name: `【${name}】train`,
            type: "line",
            smooth: true,
            data: data.train_box_loss || []
        });

        loss.push({
            name: `【${name}】val`,
            type: "line",
            smooth: true,
            data: data.val_box_loss || []
        });

        pr.push({
            name: `【${name}】precision`,
            type: "line",
            data: data.precision || []
        });

        pr.push({
            name: `【${name}】recall`,
            type: "line",
            data: data.recall || []
        });

        map.push({
            name: `【${name}】mAP50`,
            type: "line",
            data: data.map50 || []
        });

        map.push({
            name: `【${name}】mAP50-95`,
            type: "line",
            data: data.map5095 || []
        });
    });

    return { loss, pr, map, xAxis };
}


// 更新图
export function updateChart(chart, series) {

        chart.setOption({
            legend: { data: series.map(s => s.name) },
            series: series
        }, false);
}