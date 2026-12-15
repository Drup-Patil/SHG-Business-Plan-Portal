// fetch wrapper for /api/v1: adds the Bearer token, refreshes it once on 401,
// and throws ApiError carrying the backend's bilingual message.
const ACCESS = "shg.access";
const REFRESH = "shg.refresh";

export const tokens = {
  get access() { return localStorage.getItem(ACCESS); },
  get refresh() { return localStorage.getItem(REFRESH); },
  set(access: string, refresh: string) {
    localStorage.setItem(ACCESS, access);
    localStorage.setItem(REFRESH, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS);
    localStorage.removeItem(REFRESH);
  },
};

export class ApiError extends Error {
  constructor(
    public code: string,
    public status: number,
    public message_en?: string,
    public message_mr?: string,
  ) {
    super(code);
  }
}

export const LOGOUT_EVENT = "shg:logout";

function send(path: string, init: RequestInit) {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "Accept-Language": localStorage.getItem("shg.lang") ?? "mr",
    ...(init.headers as Record<string, string>),
  };
  if (tokens.access) headers.Authorization = `Bearer ${tokens.access}`;
  return fetch(`/api/v1${path}`, { ...init, headers });
}

let refreshing: Promise<boolean> | null = null;
function tryRefresh(): Promise<boolean> {
  if (!tokens.refresh) return Promise.resolve(false);
  refreshing ??= fetch("/api/v1/auth/refresh", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: tokens.refresh }),
  })
    .then(async (r) => {
      if (!r.ok) return false;
      const d = await r.json();
      tokens.set(d.access_token, d.refresh_token);
      return true;
    })
    .catch(() => false)
    .finally(() => { refreshing = null; });
  return refreshing;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isAuthCall = path.startsWith("/auth/otp") || path === "/auth/refresh";
  let res: Response;
  try {
    res = await send(path, init);
    if (res.status === 401 && !isAuthCall && (await tryRefresh())) res = await send(path, init);
  } catch {
    throw new ApiError("NETWORK", 0);
  }
  if (!res.ok) {
    const b = await res.json().catch(() => ({}));
    if (res.status === 401 && !isAuthCall) {
      tokens.clear();
      window.dispatchEvent(new Event(LOGOUT_EVENT));
    }
    throw new ApiError(b.code ?? "NETWORK", res.status, b.message_en, b.message_mr);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export const post = <T>(path: string, body?: unknown) =>
  api<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });
export const patch = <T>(path: string, body: unknown) =>
  api<T>(path, { method: "PATCH", body: JSON.stringify(body) });

/** Downloads a file (CSV/JSON export) with the auth header. */
export async function download(path: string, filename: string): Promise<void> {
  let res = await send(path, {});
  if (res.status === 401 && (await tryRefresh())) res = await send(path, {});
  if (!res.ok) throw new ApiError("DOWNLOAD_FAILED", res.status);
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
