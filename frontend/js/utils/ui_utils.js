// frontend/js/utils/ui_utils.js — Toast 通知 + 按钮 loading

// ==================== Toast ====================

let _toastTimer = null;

export function showToast(msg, type = "info") {
    // 移除旧 toast
    const old = document.getElementById("__toast");
    if (old) old.remove();
    if (_toastTimer) clearTimeout(_toastTimer);

    const colors = {
        success: "bg-green-500",
        error: "bg-red-500",
        info: "bg-blue-500"
    };

    const toast = document.createElement("div");
    toast.id = "__toast";
    toast.className =
        `fixed top-4 right-4 z-50 px-5 py-3 rounded-lg text-white text-sm shadow-lg
         transition-all duration-300 opacity-0 translate-x-4
         ${colors[type] || colors.info}`;
    toast.textContent = msg;
    document.body.appendChild(toast);

    // 动画入场
    requestAnimationFrame(() => {
        toast.classList.remove("opacity-0", "translate-x-4");
    });

    // 3 秒后自动消失
    _toastTimer = setTimeout(() => {
        toast.classList.add("opacity-0", "translate-x-4");
        toast.addEventListener("transitionend", () => toast.remove());
    }, 3000);
}


// ==================== 按钮 Loading ====================

const _loadingStore = new WeakMap();

export function showLoading(btn, text = "") {
    _loadingStore.set(btn, {
        originalText: btn.textContent,
        originalDisabled: btn.disabled
    });
    btn.disabled = true;
    btn.textContent = text || "处理中...";
    btn.classList.add("opacity-60", "cursor-not-allowed");
}

export function hideLoading(btn, text = "") {
    const saved = _loadingStore.get(btn);
    if (!saved) return;
    btn.disabled = saved.originalDisabled;
    btn.textContent = text || saved.originalText;
    btn.classList.remove("opacity-60", "cursor-not-allowed");
    _loadingStore.delete(btn);
}
