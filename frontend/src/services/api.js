const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(status, body) {
    super(body?.message || "Something went wrong. Please try again.");
    this.status = status;
    this.code = body?.code;
  }
  /** No usable answer from the server: the request may or may not have been applied. */
  get retryable() {
    return this.status === 0 || this.status === 429 || this.status >= 500;
  }
}

let reachability = () => {};
export const onReachability = (fn) => { reachability = fn; };

export async function api(path, { method = "GET", body, headers = {} } = {}) {
  let response;
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(), 15000);
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      credentials: "include",
      signal: abort.signal,
      headers: {
        "X-Requested-With": "mk-hotel",
        ...(body ? { "Content-Type": "application/json" } : {}),
        ...headers,
      },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    reachability(false);
    throw new ApiError(0, { message: "Cannot reach the server. Check the connection." });
  } finally {
    clearTimeout(timer);
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    const status = response.ok ? 502 : response.status;
    reachability(status < 500);
    throw new ApiError(status, data || { message: "The server is not responding correctly." });
  }
  reachability(true);
  return data;
}

export function socketUrl() {
  const url = new URL(`${BASE}/api/ws`, window.location.href);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.toString();
}

export const query = (params) => {
  const q = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== "" && v !== undefined && v !== null)).toString();
  return q ? `?${q}` : "";
};
