import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Card,
  CardContent,
  Stack,
  Typography,
} from "@mui/material";
import { Link } from "react-router-dom";
import { api, errorMessage, type Review } from "../api";
import { useAuth } from "../store/AuthContext";
export default function Moderation() {
  const { user, loading } = useAuth(),
    allowed = !!user && ["admin", "moderator"].includes(user.role);
  const [items, setItems] = useState<Review[]>([]),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const load = async () => {
    try {
      setItems((await api.get("/moderation/reviews")).data);
    } catch (e) {
      setError(errorMessage(e));
    }
  };
  useEffect(() => {
    if (allowed) void load();
  }, [allowed]);
  const moderate = async (id: number, status: string) => {
    setBusy(true);
    try {
      await api.patch("/moderation/reviews/" + id, { status });
      await load();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };
  if (loading) return <Typography>Загрузка...</Typography>;
  if (!allowed) return <Alert severity="warning">Недостаточно прав.</Alert>;
  return (
    <Stack spacing={2}>
      <Typography variant="h4">Модерация отзывов</Typography>
      {error && <Alert severity="error">{error}</Alert>}
      {items.length === 0 && (
        <Alert severity="info">Нет отзывов, ожидающих проверки.</Alert>
      )}
      {items.map((r) => (
        <Card key={r.id}>
          <CardContent>
            <Typography fontWeight={600}>
              {r.author} · {r.rating}/5
            </Typography>
            <Button component={Link} to={"/publications/" + r.publication_id}>
              Публикация №{r.publication_id}
            </Button>
            <Typography sx={{ my: 2 }}>{r.text}</Typography>
            <Stack direction="row" spacing={1}>
              <Button
                variant="contained"
                disabled={busy}
                onClick={() => moderate(r.id, "approved")}
              >
                Одобрить
              </Button>
              <Button
                disabled={busy}
                color="error"
                onClick={() => moderate(r.id, "rejected")}
              >
                Отклонить
              </Button>
            </Stack>
          </CardContent>
        </Card>
      ))}
    </Stack>
  );
}
