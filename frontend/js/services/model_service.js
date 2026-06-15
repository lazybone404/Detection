import { request } from "../utils/request.js";

export const ModelAPI = {

    list: () => request("/api/model/list"),

    upload: (file) => {

        const form = new FormData();
        form.append("model", file);

        return request("/api/model/upload", {
            method: "POST",
            body: form
        });
    },

    delete: (name) =>
        request("/api/model/delete", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name })
        })
};