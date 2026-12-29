import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { Link, useNavigate } from "react-router-dom";
import { api, errorMessage, type Publication, type Metadata } from "../api";
import { useAuth } from "../store/AuthContext";
export default function Catalog() {
  const [items, setItems] = useState<Publication[]>([]),
    [results, setResults] = useState<Metadata[]>([]);
  const [q, setQ] = useState(""),
    [author, setAuthor] = useState(""),
    [year, setYear] = useState(""),
    [error, setError] = useState(""),
    [loading, setLoading] = useState(false),
    [offset, setOffset] = useState(0);
  const [remote, setRemote] = useState(false);
  const { user } = useAuth();
  const navigate = useNavigate();
  const load = async (next = 0) => {
    setLoading(true);
    setError("");
    setRemote(false);
    try {
      const r = await api.get("/publications", {
        params: {
          q: q || undefined,
          author: author || undefined,
          year: year || undefined,
          offset: next,
          limit: 20,
        },
      });
      setItems(r.data);
      setOffset(next);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => {
    void load();
  }, []);
  const search = async () => {
    setLoading(true);
    setError("");
    setRemote(true);
    setResults([]);
    try {
      const r = await api.get("/publications/search/openalex", {
        params: { q },
      });
      setResults(r.data.items);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  };
  const importItem = async (identifier: string, doi = false) => {
    setError("");
    setLoading(true);
    try {
      const r = await api.post(
        doi ? "/publications/import/doi" : "/publications/import/openalex",
        null,
        { params: doi ? { doi: identifier } : { identifier } },
      );
      navigate("/publications/" + r.data.id);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  };
  return (
    <Stack spacing={2.5}>
      <Typography variant="h4" fontWeight={700}>
        Научные публикации
      </Typography>
      <Card>
        <CardContent>
          <Stack spacing={2}>
            <TextField
              label="Название или DOI"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
            />
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
              <TextField
                fullWidth
                label="Автор"
                value={author}
                onChange={(e) => setAuthor(e.target.value)}
              />
              <TextField
                label="Год"
                type="number"
                value={year}
                onChange={(e) => setYear(e.target.value)}
              />
            </Stack>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
              <Button
                variant="contained"
                disabled={loading}
                onClick={() => load()}
              >
                Поиск в каталоге
              </Button>
              <Button
                variant="outlined"
                disabled={!user || loading || q.trim().length < 2}
                onClick={search}
              >
                Поиск в OpenAlex
              </Button>
              <Button
                disabled={!user || loading || !q.trim()}
                onClick={() => importItem(q, true)}
              >
                Импорт DOI
              </Button>
            </Stack>
            {!user && (
              <Typography variant="caption" color="text.secondary">
                Для поиска в OpenAlex и импорта войдите в систему.
              </Typography>
            )}
          </Stack>
        </CardContent>
      </Card>
      {error && <Alert severity="error">{error}</Alert>}
      {loading && <CircularProgress size={26} />}
      <Typography variant="h6">
        {remote ? "Результаты OpenAlex" : "Локальный каталог"}
      </Typography>
      {(remote ? results : items).map((p, i) => (
        <Card key={p.openalex_id || p.doi || i}>
          <CardContent>
            <Typography variant="h6" fontWeight={600}>
              {p.title}
            </Typography>
            <Typography color="text.secondary">
              {p.authors.join(", ")} · {p.publication_year || "Год не указан"}
            </Typography>
            <Typography variant="body2" sx={{ my: 1 }}>
              {p.abstract?.slice(0, 320) || "Аннотация отсутствует"}
            </Typography>
            {p.doi && <Typography variant="caption">DOI: {p.doi}</Typography>}
            <br />
            {"id" in p ? (
              <Button
                component={Link}
                to={"/publications/" + (p as Publication).id}
              >
                Открыть публикацию
              </Button>
            ) : (
              <Button
                disabled={loading || !(p.openalex_id || p.doi)}
                onClick={() => importItem(p.openalex_id || p.doi || "")}
              >
                Импортировать
              </Button>
            )}
          </CardContent>
        </Card>
      ))}
      {!loading && (remote ? results : items).length === 0 && (
        <Alert severity="info">Публикации не найдены.</Alert>
      )}
      {!remote && (
        <Stack direction="row" spacing={2} alignItems="center">
          <Button
            disabled={offset === 0 || loading}
            onClick={() => load(Math.max(0, offset - 20))}
          >
            Назад
          </Button>
          <Typography>Страница {Math.floor(offset / 20) + 1}</Typography>
          <Button
            disabled={items.length < 20 || loading}
            onClick={() => load(offset + 20)}
          >
            Далее
          </Button>
        </Stack>
      )}
    </Stack>
  );
}
