// Thin client for the FastAPI backend (contract: backend/openapi.json).
const BASE = import.meta.env.VITE_API_BASE || "/api";

export function getToken() {
  return sessionStorage.getItem("aip_token");
}
export function setToken(t) {
  if (t) sessionStorage.setItem("aip_token", t);
  else sessionStorage.removeItem("aip_token");
}

async function request(path, { method = "GET", body, form, raw } = {}) {
  const headers = {};
  const t = getToken();
  if (t) headers.Authorization = `Bearer ${t}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const r = await fetch(BASE + path, { method, headers, body: payload });
  if (r.status === 401) {
    setToken(null);
    throw new Error("Session expired, please sign in again");
  }
  if (!r.ok) {
    let msg = `${r.status} ${r.statusText}`;
    try {
      const j = await r.json();
      msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {}
    throw new Error(msg);
  }
  return raw ? r : r.json();
}

export const api = {
  async login(email, password) {
    const form = new URLSearchParams({ username: email, password });
    const r = await fetch(BASE + "/auth/login", { method: "POST", body: form });
    if (!r.ok) throw new Error("Wrong e-mail or password");
    setToken((await r.json()).access_token);
  },
  register: (email, full_name, password) =>
    request("/auth/register", { method: "POST", body: { email, full_name, password } }),
  me: () => request("/auth/me"),
  meta: () => request("/meta"),
  users: () => request("/users"),
  upload(file, studentId) {
    const form = new FormData();
    form.append("file", file);
    if (studentId) form.append("student_id", studentId);
    return request("/submissions", { method: "POST", form });
  },
  reports: () => request("/reports"),
  report: (id) => request(`/reports/${id}`),
  analyze: (submissionId) => request(`/submissions/${submissionId}/analyze`, { method: "POST" }),
  release: (id) => request(`/reports/${id}/release`, { method: "POST" }),
  contests: (reportId) => request(`/contests?report_id=${reportId}`),
  decide: (id, status, decision) => request(`/contests/${id}/decide`, { method: "POST", body: { status, decision } }),
  contest: (id, message) => request(`/reports/${id}/contest`, { method: "POST", body: { message } }),
  purposes: () => request("/privacy/purposes"),
  consents: () => request("/privacy/consents"),
  giveConsent: (version, purposes) =>
    request("/privacy/consents", { method: "POST", body: { version, purposes } }),
  async downloadPdf(id) {
    const r = await request(`/reports/${id}/pdf`, { raw: true });
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = `report_${id}.pdf`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  },
};
