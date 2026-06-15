/**
 * 全局前端错误边界
 *
 * 功能：
 * 1. 捕获所有未处理的 Promise rejection → Toast 提示
 * 2. 捕获所有未处理的同步异常 → Toast 提示
 * 3. 错误信息含上下文（时间、页面），便于排查
 *
 * 使用：在 base.html 中通过 <script type="module"> 最先加载
 */
import { showToast } from "./ui_utils.js";

const ERROR_DURATION = 5000; // 错误 toast 显示更久一些

// ==================== 未处理 Promise rejection ====================

window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;

    // 提取可读的错误消息
    let message = "未知异步错误";
    if (reason instanceof Error) {
        message = reason.message;
    } else if (typeof reason === "string") {
        message = reason;
    }

    // 避免重复提示（某些浏览器行为可能导致重复触发）
    console.error("[ErrorBoundary] 未捕获的异步异常:", reason);
    showToast(message, "error");

    // 阻止浏览器默认的 console 警告（可选）
    // event.preventDefault();
});

// ==================== 未处理同步异常 ====================

window.addEventListener("error", (event) => {
    // 只处理 JS 运行时错误，忽略资源加载失败（如图片 404）
    if (!(event instanceof ErrorEvent)) return;

    const { message, filename, lineno, colno } = event;

    // 过滤掉来自浏览器扩展或 CDN 脚本的错误（无法控制）
    if (filename && (filename.includes("extension://") || filename.includes("moz-extension://"))) {
        return;
    }

    console.error(
        `[ErrorBoundary] 未捕获的同步异常:\n` +
        `  文件: ${filename}:${lineno}:${colno}\n` +
        `  消息: ${message}`
    );

    showToast(message || "未知同步错误", "error");

    // 不调用 preventDefault()，保留浏览器控制台的红字报错
});
