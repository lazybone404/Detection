import { request } from "../utils/request.js";


export async function getProjects() {
    return await request("/api/metrics/projects");
}

export async function getExperiments(project) {
    return await request(`/api/metrics/experiments?project=${project}`);
}


export async function getMetrics(project, exp) {
    return await request(`/api/metrics/metrics?project=${project}&exp=${exp}`);
}

export async function getFiles(project, exp) {
    return await request(`/api/metrics/files?project=${project}&exp=${exp}`);
}

export function getFileUrl(project, exp, path) {
    return `/api/metrics/file?project=${project}&exp=${exp}&path=${encodeURIComponent(path)}`;
}