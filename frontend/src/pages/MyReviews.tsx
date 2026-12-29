import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Card,
  CardContent,
  Chip,
  Stack,
  Typography,
} from "@mui/material";
import { Link } from "react-router-dom";
import { api, errorMessage, labels, type Review } from "../api";
import { useAuth } from "../store/AuthContext";
import ReviewForm, { type FormData } from "../components/ReviewForm";
export default function MyReviews() {
  const { user, loading } = useAuth();
  const [items, setItems] = useState<Review[]>([]),
    [editing, setEditing] = useState<number | null>(null),
    [error, setError] = useState("");
  const load = async () => {
    try {
      setItems((await api.get("/reviews/mine")).data);
    } catch (e) {
      setError(errorMessage(e));
    }
  };
  useEffect(() => {
    if (user) void load();
  }, [user]);
  const save = async (id: number, data: FormData) => {
    try {
      await api.patch("/reviews/" + id, data);
      setEditing(null);
      await load();
    } catch (e) {
      setError(errorMessage(e));
      throw e;
    }
  };
  const remove = async (id: number) => {
    if (!window.confirm("Удалить отзыв?")) return;
    try {
      await api.delete("/reviews/" + id);
      await load();
    } catch (e) {
      setError(errorMessage(e));
    }
  };
  if (loading) return <Typography>Загрузка...</Typography>;
  if (!user) return <Alert severity="info">Войдите в систему.</Alert>;
  return (
    <Stack spacing={2}>
      <Typography variant="h4">Мои отзывы</Typography>
      {error && <Alert severity="error">{error}</Alert>}
      {items.length === 0 && (
        <Typography>Вы ещё не оставляли отзывы.</Typography>
      )}
      {items.map((r) => (
        <Card key={r.id}>
          <CardContent>
            <Stack spacing={1}>
              <Chip sx={{ alignSelf: "start" }} label={labels[r.status]} />
              <Button
                sx={{ alignSelf: "start" }}
                component={Link}
                to={"/publications/" + r.publication_id}
              >
                Публикация №{r.publication_id}
              </Button>
              {editing === r.id ? (
                <>
                  <ReviewForm
                    initial={r}
                    button="Сохранить изменения"
                    onSave={(data) => save(r.id, data)}
                  />
                  <Button onClick={() => setEditing(null)}>Отмена</Button>
                </>
              ) : (
                <>
                  <Typography>
                    {r.rating}/5 · {r.text}
                  </Typography>
                  <Stack direction="row">
                    <Button onClick={() => setEditing(r.id)}>
                      Редактировать
                    </Button>
                    <Button color="error" onClick={() => remove(r.id)}>
                      Удалить
                    </Button>
                  </Stack>
                </>
              )}
            </Stack>
          </CardContent>
        </Card>
      ))}
    </Stack>
  );
}
