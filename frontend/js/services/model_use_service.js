// ================= 获取模型列表 =================
export async function getModels() {
    const res = await fetch("/api/model/list");

    if (!res.ok) {
        throw new Error("获取模型列表失败");
    }

    const json = await res.json();
    return json.data;
}


// ================= 推理 =================
export async function runModelInference(file, model, heatmap) {

    const formData = new FormData();
    formData.append("image", file);

    const res = await fetch(
        `/api/infer/upload?model=${model}&heatmap=${heatmap}`,
        {
            method: "POST",
            body: formData
        }
    );

    if (!res.ok) {
        throw new Error("推理失败");
    }

    const contentType = res.headers.get("content-type");

    //YOLO：返回图片
    if (contentType.includes("image")) {
        return await res.blob();
    }

    //分类：返回JSON
    return await res.json();
}