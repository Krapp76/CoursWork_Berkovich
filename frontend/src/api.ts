import axios from "axios";
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
});
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
export function errorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((x) => x.msg).join("; ");
  }
  return "Не удалось выполнить запрос. Проверьте подключение к серверу.";
}
export type User = {
  id: number;
  full_name: string;
  email: string;
  role: string;
};
export type Metadata = {
  doi: string | null;
  openalex_id: string | null;
  title: string;
  authors: string[];
  abstract: string | null;
  publication_year: number | null;
  journal: string | null;
  url: string | null;
};
export type Publication = Metadata & { id: number };
export type Review = {
  id: number;
  publication_id: number;
  user_id: number;
  author: string;
  rating: number;
  text: string;
  sentiment: string | null;
  status: string;
  tags: string[];
  created_at: string;
};
export type External = {
  id: number;
  source: string;
  author: string | null;
  text: string;
  sentiment: string | null;
  url: string | null;
  created_at: string | null;
};
export const labels: Record<string, string> = {
  positive: "Положительная",
  neutral: "Нейтральная",
  negative: "Отрицательная",
  unknown: "Не определена",
  pending: "На модерации",
  approved: "Одобрен",
  rejected: "Отклонён",
  local: "Внутренние отзывы",
  reddit: "Reddit",
  hackernews: "Hacker News",
};
export function safeUrl(url: string | null) {
  if (!url) return undefined;
  try {
    const u = new URL(url);
    return ["http:", "https:"].includes(u.protocol) ? u.href : undefined;
  } catch {
    return undefined;
  }
}
