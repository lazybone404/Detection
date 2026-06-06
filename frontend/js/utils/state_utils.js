// 文件：js/utils/state_utils.js

let loading = false;

export async function withLoading(fn) {

    if (loading) return;

    loading = true;

    try {
        await fn();
    } finally {
        loading = false;
    }
}