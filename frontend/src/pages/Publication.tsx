import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  Alert,
  Button,
  Card,
  CardContent,
  Chip,
  Rating,
  Stack,
  Typography,
} from "@mui/material";
import {
  api,
  errorMessage,
  labels,
  safeUrl,
  type Publication,
  type Review,
  type External,
} from "../api";
import { useAuth } from "../store/AuthContext";
import ReviewForm, { type FormData } from "../components/ReviewForm";
export default function PublicationPage() {
  const { id } = useParams(),
    { user } = useAuth();
  const [item, setItem] = useState<Publication | null>(null),
    [reviews, setReviews] = useState<Review[]>([]),
    [external, setExternal] = useState<External[]>([]),
    [error, setError] = useState(""),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const load = async () => {
    try {
      const [p, r, x] = await Promise.all([
        api.get("/publications/" + id),
        api.get(`/publications/${id}/reviews`),
        api.get("/external/" + id),
      ]);
      setItem(p.data);
      setReviews(r.data);
      setExternal(x.data);
    } catch (e) {
      setError(errorMessage(e));
    }
  };
  useEffect(() => {
    void load();
  }, [id]);
  const save = async (data: FormData) => {
    setError("");
    setMessage("");
    try {
      await api.post("/reviews", { publication_id: Number(id), ...data });
      setMessage(
        "Отзыв отправлен. Его статус можно проверить в разделе «Мои отзывы».",
      );
    } catch (e) {
      setError(errorMessage(e));
      throw e;
    }
  };
  const collect = async (source: string) => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const r = await api.post(`/external/${source}/${id}`);
      setMessage(`Найдено: ${r.data.found}. Добавлено: ${r.data.added}.`);
      await load();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };
  if (!item)
    return (
      <Alert severity={error ? "error" : "info"}>
        {error || "Загрузка публикации..."}
      </Alert>
    );
  return (
    <Stack spacing={3}>
      <Button component={Link} to="/" sx={{ alignSelf: "start" }}>
        ← Каталог
      </Button>
      <Card>
        <CardContent>
          <Typography variant="h4" fontWeight={700}>
            {item.title}
          </Typography>
          <Typography color="text.secondary" sx={{ my: 1 }}>
            {item.authors.join(", ")} · {item.publication_year || "—"} ·{" "}
            {item.journal || "—"}
          </Typography>
          {item.doi && <Typography variant="body2">DOI: {item.doi}</Typography>}
          {safeUrl(item.url) && (
            <Button
              component="a"
              href={safeUrl(item.url)}
              target="_blank"
              rel="noreferrer"
            >
              Источник публикации
            </Button>
          )}
          <Typography sx={{ mt: 2 }}>
            {item.abstract || "Аннотация отсутствует."}
          </Typography>
        </CardContent>
      </Card>
      {error && <Alert severity="error">{error}</Alert>}
      {message && <Alert severity="success">{message}</Alert>}
      <Typography variant="h5">Отзывы пользователей</Typography>
      {reviews.length === 0 && (
        <Typography color="text.secondary">
          Одобренных отзывов пока нет.
        </Typography>
      )}
      {reviews.map((r) => (
        <Card key={r.id}>
          <CardContent>
            <Typography fontWeight={600}>{r.author}</Typography>
            <Rating value={r.rating} readOnly size="small" />
            <Typography sx={{ my: 1, whiteSpace: "pre-wrap" }}>
              {r.text}
            </Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap">
              <Chip size="small" label={labels[r.sentiment || "unknown"]} />
              {r.tags.map((t) => (
                <Chip key={t} size="small" label={t} variant="outlined" />
              ))}
            </Stack>
          </CardContent>
        </Card>
      ))}
      <Card>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 2 }}>
            Добавить отзыв
          </Typography>
          {user ? (
            <ReviewForm onSave={save} />
          ) : (
            <Button component={Link} to="/login">
              Войдите, чтобы оставить отзыв
            </Button>
          )}
        </CardContent>
      </Card>
      <Typography variant="h5">Обсуждения на внешних площадках</Typography>
      {user && ["admin", "moderator"].includes(user.role) && (
        <Stack direction="row" spacing={1}>
          <Button
            variant="outlined"
            disabled={busy}
            onClick={() => collect("hackernews")}
          >
            Собрать Hacker News
          </Button>
          <Button
            variant="outlined"
            disabled={busy}
            onClick={() => collect("reddit")}
          >
            Собрать Reddit
          </Button>
        </Stack>
      )}
      {external.length === 0 && (
        <Typography color="text.secondary">
          Внешних комментариев пока нет.
        </Typography>
      )}
      {external.map((x) => (
        <Card key={x.id}>
          <CardContent>
            <Stack direction="row" spacing={1}>
              <Chip size="small" label={labels[x.source]} />
              <Typography>{x.author || "Автор не указан"}</Typography>
              <Chip size="small" label={labels[x.sentiment || "unknown"]} />
            </Stack>
            <Typography sx={{ my: 1, whiteSpace: "pre-wrap" }}>
              {x.text}
            </Typography>
            {safeUrl(x.url) && (
              <Button
                component="a"
                href={safeUrl(x.url)}
                target="_blank"
                rel="noreferrer"
              >
                Оригинал комментария
              </Button>
            )}
          </CardContent>
        </Card>
      ))}
    </Stack>
  );
}
