import { request } from "../utils/request.js";

export function startTrain(config) {
    return request("/api/train/train", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(config)
    });
}

export function stopTrain() {
    return request("/api/train/stop", {
        method: "POST"
    });
}