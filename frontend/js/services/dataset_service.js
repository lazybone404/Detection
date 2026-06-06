import { request } from "../utils/request.js";

export function uploadDataset(file) {
    const formData = new FormData();
    formData.append("file", file);

    return request("/api/dataset/upload", {
        method: "POST",
        body: formData
    });
}

export function listDatasets() {
    return request("/api/dataset/list");
}