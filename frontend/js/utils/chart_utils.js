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

        graphic: [{
            type: 'text',
            left: 'center',
            top: 'middle',
            style: {
                text: '请选择实验并点击加载',
                fill: '#999',
                fontSize: 14
            }
        }]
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

        graphic: [{
            type: 'text',
            left: 'center',
            top: 'middle',
            style: {
                text: '请选择实验并点击加载',
                fill: '#999',
                fontSize: 14
            }
        }]
    }, true);
}


// ==================== 模式切换 ====================

/**
 * 切换图表显示模式（保留数据）
 * @param {echarts.ECharts} chart
 * @param {'advanced'|'simple'} mode
 * @param {object[]} currentSeries - 当前系列数据
 * @param {string} title - 图表标题
 * @param {string} color - 颜色
 * @param {boolean} isSingleExp - 是否单实验（决定 areaStyle）
 */
export function toggleChartMode(chart, mode, currentSeries, title, color, isSingleExp) {
    const series = currentSeries.map(s => {
        const cloned = { ...s };
        if (mode === 'simple') {
            // 简洁模式：去掉 areaStyle
            delete cloned.areaStyle;
        } else if (isSingleExp) {
            // 高级模式 + 单实验：恢复 areaStyle
            cloned.areaStyle = {
                color: makeGradientColor(color),
                opacity: s.name.includes('val') ? 0.4 : 0.8
            };
        }
        return cloned;
    });

    const isAdvanced = mode === 'advanced';

    chart.setOption({
        grid: isAdvanced ? { ...GRID_ADVANCED } : { ...GRID_SIMPLE },
        toolbox: isAdvanced ? {
            right: 10,
            top: 0,
            feature: { saveAsImage: { title: '保存为图片', pixelRatio: 2 } }
        } : null,
        dataZoom: isAdvanced ? [{
            type: 'slider',
            start: 0,
            end: 100,
            height: 22,
            bottom: 30,
            borderColor: '#d1d5db',
            fillerColor: '#3b82f620',
            handleStyle: { color: '#3b82f6' }
        }] : null,
        yAxis: {
            splitLine: {
                lineStyle: isAdvanced
                    ? { type: 'dashed', color: '#e5e7eb' }
                    : { color: '#e5e7eb' }
            }
        },
        tooltip: isAdvanced ? {
            trigger: 'axis',
            valueFormatter: (val) => {
                if (val == null) return '-';
                return Number(val).toFixed(4);
            }
        } : { trigger: 'axis' },
        title: {
            text: title,
            left: 'center',
            top: isAdvanced ? 4 : undefined,
            textStyle: {
                fontSize: 14,
                fontWeight: 600,
                color: '#374151',
                overflow: 'truncate',
                width: 200
            }
        },
        series,
        graphic: null  // 清除占位（replace 模式）
    }, true);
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
    // 先单独清除 graphic（merge 模式下 null 可能不生效）
    chart.setOption({ graphic: [] }, false);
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
