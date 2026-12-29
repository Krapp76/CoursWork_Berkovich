import { useState } from "react";
import { Stack, Rating, TextField, Button } from "@mui/material";
import type { Review } from "../api";
export type FormData = { rating: number; text: string; tags: string[] };
export default function ReviewForm({
  initial,
  onSave,
  button = "Отправить на модерацию",
}: {
  initial?: Review;
  onSave: (data: FormData) => Promise<void>;
  button?: string;
}) {
  const [rating, setRating] = useState(initial?.rating || 5),
    [text, setText] = useState(initial?.text || ""),
    [tags, setTags] = useState(initial?.tags.join(", ") || ""),
    [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    try {
      await onSave({
        rating,
        text: text.trim(),
        tags: [
          ...new Set(
            tags
              .split(",")
              .map((t) => t.trim())
              .filter(Boolean),
          ),
        ].slice(0, 15),
      });
      if (!initial) {
        setText("");
        setTags("");
      }
    } catch {
      /* parent shows error */
    } finally {
      setBusy(false);
    }
  };
  return (
    <Stack spacing={2}>
      <Rating value={rating} onChange={(_, v) => setRating(v || 1)} />
      <TextField
        multiline
        minRows={4}
        label="Текст отзыва"
        value={text}
        onChange={(e) => setText(e.target.value)}
        helperText="От 10 до 10 000 символов"
      />
      <TextField
        label="Теги через запятую"
        value={tags}
        onChange={(e) => setTags(e.target.value)}
      />
      <Button
        variant="contained"
        disabled={busy || text.trim().length < 10 || text.length > 10000}
        onClick={submit}
      >
        {button}
      </Button>
    </Stack>
  );
}
