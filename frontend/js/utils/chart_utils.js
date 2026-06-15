// frontend/js/utils/chart_utils.js
// 图表初始化 & 更新工具 — 支持 dataZoom / areaStyle / toolbox 导出 / 模式切换


// ==================== 颜色工具 ====================

const PALETTE = ['#3b82f6', '#ef4444', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899'];

/** 返回调色板中第 index 个颜色（循环） */
export function makeColorPalette(index) {
    return PALETTE[index % PALETTE.length];
}

/** 检查 ECharts 全局是否加载 */
function ensureEcharts() {
    if (typeof echarts === 'undefined') {
        throw new Error('ECharts 库未加载，请检查 CDN 连接');
    }
}

/** 根据 hex 生成 ECharts linearGradient（浅→深） */
export function makeGradientColor(hex) {
    ensureEcharts();
    return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: hex + '40' },
        { offset: 1, color: hex + '08' }
    ]);
}


// ==================== Grid 配置 ====================

const GRID_ADVANCED = { left: 50, right: 30, top: 60, bottom: 55 };
const GRID_SIMPLE = { left: 40, right: 20, top: 50, bottom: 30 };


// ==================== 高级图表初始化 ====================

export function initSingleChart(chart, title, color = '#3b82f6') {
    chart.setOption({
        title: {
            text: title,
            left: 'center',
            top: 4,
            textStyle: {
                fontSize: 14,
                fontWeight: 600,
                color: '#374151',
                overflow: 'truncate',
                width: 200
            }
        },

        tooltip: {
            trigger: 'axis',
            valueFormatter: (val) => {
                if (val == null) return '-';
                return Number(val).toFixed(4);
            }
        },

        legend: {
            data: [],
            bottom: 0,
            textStyle: { fontSize: 11 }
        },

        toolbox: {
            right: 10,
            top: 0,
            feature: {
                saveAsImage: {
                    title: '保存为图片',
                    pixelRatio: 2
                }
            }
        },

        grid: { ...GRID_ADVANCED },

        xAxis: {
            type: 'category',
            data: [],
            nameTextStyle: { fontSize: 11 }
        },

        yAxis: {
            type: 'value',
            nameTextStyle: { fontSize: 11 },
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

        series: [],

        graphic: []  // 占位提示通过页面 statusText 展示，避免 ECharts merge 模式清除失败
    }, true);
}


// ==================== 简洁图表初始化（原始样式） ====================

export function initSimpleChart(chart, title, color = '#3b82f6') {
    chart.setOption({
        title: {
            text: title,
            left: 'center',
            textStyle: {
                fontSize: 14,
                fontWeight: 600,
                color: '#374151',
                overflow: 'truncate',
                width: 200
            }
        },

        tooltip: { trigger: 'axis' },

        legend: {
            data: [],
            bottom: 0,
            textStyle: { fontSize: 11 }
        },

        toolbox: null,
        dataZoom: null,

        grid: { ...GRID_SIMPLE },

        xAxis: {
            type: 'category',
            data: []
        },

        yAxis: {
            type: 'value',
            splitLine: { lineStyle: { color: '#e5e7eb' } }
        },

        series: [],

        graphic: []  // 占位提示通过页面 statusText 展示，避免 ECharts merge 模式清除失败
    }, true);
}


// ==================== 模式切换 ====================

/**
 * 切换图表显示模式（保留数据）。
 * 采用销毁+重建策略，避免 notMerge 模式下 ECharts 内部状态不一致导致的
 * cartesian2d 初始化错误。
 *
 * @param {echarts.ECharts} chart - 当前图表实例（会被销毁）
 * @param {'advanced'|'simple'} mode
 * @param {object[]} currentSeries - 当前系列数据
 * @param {string} title - 图表标题
 * @param {string} color - 颜色
 * @param {boolean} isSingleExp - 是否单实验（决定 areaStyle）
 * @returns {echarts.ECharts} 新的图表实例
 */
export function toggleChartMode(chart, mode, currentSeries, title, color, isSingleExp) {
    ensureEcharts();
    const dom = chart.getDom();
    chart.dispose();

    const newChart = echarts.init(dom);

    if (mode === 'simple') {
        initSimpleChart(newChart, title, color);
    } else {
        initSingleChart(newChart, title, color);
    }

    // 有缓存数据时恢复数据
    if (currentSeries && currentSeries.length > 0) {
        const series = currentSeries.map(s => {
            const cloned = { ...s };
            if (mode === 'simple') {
                delete cloned.areaStyle;
            } else if (isSingleExp) {
                cloned.areaStyle = {
                    color: makeGradientColor(color),
                    opacity: s.name.includes('val') ? 0.4 : 0.8
                };
            }
            return cloned;
        });
        updateChart(newChart, series);
    }

    return newChart;
}


// ==================== 构建系列数据 ====================

export function buildSeries(exps, results) {
    const loss = [];
    const pr = [];
    const mapSer = [];

    results.forEach((data, i) => {
        const name = exps[i];
        const color = makeColorPalette(i);
        const isSingle = results.length === 1;

        const baseStyle = {
            type: 'line',
            symbol: 'circle',
            symbolSize: 4,
            smooth: true,
            lineStyle: { width: 2, color },
            itemStyle: { color }
        };

        if (isSingle) {
            baseStyle.areaStyle = {
                color: makeGradientColor(color),
                opacity: 0.8
            };
        }

        loss.push({
            ...baseStyle,
            name: `[${name}] train`,
            data: data.train_box_loss || []
        });

        loss.push({
            ...baseStyle,
            name: `[${name}] val`,
            data: data.val_box_loss || [],
            lineStyle: { ...baseStyle.lineStyle, type: 'dashed' },
            areaStyle: isSingle ? {
                color: makeGradientColor(color),
                opacity: 0.4
            } : undefined
        });

        pr.push({
            ...baseStyle,
            name: `[${name}] precision`,
            data: data.precision || []
        });

        pr.push({
            ...baseStyle,
            name: `[${name}] recall`,
            data: data.recall || [],
            lineStyle: { ...baseStyle.lineStyle, type: 'dashed' }
        });

        mapSer.push({
            ...baseStyle,
            name: `[${name}] mAP50`,
            data: data.map50 || []
        });

        mapSer.push({
            ...baseStyle,
            name: `[${name}] mAP50-95`,
            data: data.map5095 || [],
            lineStyle: { ...baseStyle.lineStyle, type: 'dashed' }
        });
    });

    return { loss, pr, map: mapSer };
}


// ==================== 更新图表 ====================

export function updateChart(chart, series, xData = null) {
    const option = {
        legend: { data: series.map(s => s.name) },
        series
    };
    if (xData && xData.length > 0) {
        option.xAxis = { data: xData };
    }
    // merge 模式更新，保留 xAxis/yAxis/tooltip/grid 等初始配置
    chart.setOption(option, false);
}
