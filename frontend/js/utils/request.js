export async function request(url, options = {}) {
    const response = await fetch(url, options);

    const contentType = response.headers.get("content-type");

    if (contentType && contentType.includes("image")) {
        return await response.blob();
    }

    let data;
    try {
        data = await response.json();
    } catch (e) {
        throw new Error("后端返回非JSON数据");
    }

    if (!response.ok || data.code !== 200) {
        throw new Error(data.message || data.msg || "请求失败");
    }

    return data.data;
}