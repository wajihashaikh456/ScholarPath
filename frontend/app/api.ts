export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  if (typeof window !== "undefined") {
    const token = sessionStorage.getItem("scholarpath-access-token");
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }
  return fetch(path.startsWith("http") ? path : `${API}${path}`, { ...init, headers });
}

export async function downloadFile(path: string, filename: string) {
  const response = await apiFetch(path);
  if (!response.ok) throw new Error("Download is unavailable");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
