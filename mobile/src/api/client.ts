const BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://10.0.2.2:8000";

let authToken: string | null = null;

export function setToken(token: string | null) {
  authToken = token;
}

export async function mobileFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      ...(init.headers || {}),
    },
  });
  if (!res.ok) {
    throw new Error(`API error (${res.status}): ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}