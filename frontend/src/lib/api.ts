const API_BASE = (
    process.env.NEXT_PUBLIC_API_URL ||
    (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "")
).replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("decisionos_token");
}

export function setStoredToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) {
    localStorage.setItem("decisionos_token", token);
  } else {
    localStorage.removeItem("decisionos_token");
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  const hasBody = options.body !== undefined && options.body !== null;
  const isFormData =
    typeof FormData !== "undefined" && options.body instanceof FormData;
  if (hasBody && !headers.has("Content-Type") && !isFormData) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new ApiError(
        "Unable to reach the DecisionOS API. Check the API URL and backend CORS configuration.",
        0
      );
    }
    throw error;
  }

  if (res.status === 204) {
    return undefined as T;
  }

  let data: unknown = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (!res.ok) {
    const detail = (data as { detail?: unknown })?.detail;
    let message = `Request failed with status ${res.status}`;
    if (typeof detail === "string") {
      message = detail;
    } else if (Array.isArray(detail)) {
      const validationMessages = detail.flatMap((item) => {
        if (typeof item !== "object" || item === null || !("msg" in item)) {
          return [];
        }
        const validation = item as { loc?: unknown; msg: unknown };
        if (typeof validation.msg !== "string") return [];
        const location = Array.isArray(validation.loc)
          ? validation.loc.filter((part) => part !== "body").join(".")
          : "";
        return [location ? `${location}: ${validation.msg}` : validation.msg];
      });
      if (validationMessages.length > 0) {
        message = validationMessages.join("; ");
      }
    } else if (
      typeof detail === "object" &&
      detail !== null &&
      "message" in detail
    ) {
      message = String((detail as { message: unknown }).message);
    }
    throw new ApiError(message, res.status, detail);
  }

  return data as T;
}
