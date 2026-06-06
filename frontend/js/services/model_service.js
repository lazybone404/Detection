import { request } from "../utils/request.js";

export const ModelAPI = {

    list: () => request("/model/list"),

    upload: (file) => {

        const form = new FormData();
        form.append("model", file);

        return request("/upload-model", {
            method: "POST",
            body: form
        });
    },

    delete: (name) =>
        request("/model/delete", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name })
        })
};