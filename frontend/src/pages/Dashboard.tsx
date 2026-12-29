import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Card,
  CardContent,
  Box,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import {
  PieChart,
  Pie,
  Tooltip,
  Cell,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  LineChart,
  Line,
  Legend,
} from "recharts";
import { api, errorMessage, labels } from "../api";

type Data = {
  total_reviews: number;
  rated_reviews: number;
  average_rating: number | null;
  sentiment_distribution: { name: string; value: number }[];
  top_publications: { id: number; title: string; count: number }[];
  timeline: { date: string; count: number }[];
  top_tags: { name: string; count: number }[];
  keywords: { name: string; count: number }[];
  top_authors: { name: string; source: string; count: number }[];
  sources: { name: string; count: number }[];
};
const color: Record<string, string> = {
  positive: "#25815e",
  neutral: "#73839b",
  negative: "#c64b48",
  unknown: "#cbd5e1",
};
export default function Dashboard() {
  const [data, setData] = useState<Data | null>(null),
    [error, setError] = useState(""),
    [from, setFrom] = useState(""),
    [to, setTo] = useState(""),
    [author, setAuthor] = useState(""),
    [sentiment, setSentiment] = useState(""),
    [source, setSource] = useState("all"),
    [busy, setBusy] = useState(false);
  const load = async () => {
    setBusy(true);
    setError("");
    try {
      const r = await api.get("/analytics/summary", {
        params: {
          date_from: from || undefined,
          date_to: to || undefined,
          author: author || undefined,
          sentiment: sentiment || undefined,
          source,
        },
      });
      setData(r.data);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    void load();
  }, []);
  return (
    <Stack spacing={3}>
      <Typography variant="h4" fontWeight={700}>
        Аналитика отзывов
      </Typography>
      <Card>
        <CardContent>
          <Stack spacing={2}>
            <Stack direction={{ xs: "column", md: "row" }} spacing={1}>
              <TextField
                type="date"
                label="От"
                slotProps={{ inputLabel: { shrink: true } }}
                value={from}
                onChange={(e) => setFrom(e.target.value)}
              />
              <TextField
                type="date"
                label="До"
                slotProps={{ inputLabel: { shrink: true } }}
                value={to}
                onChange={(e) => setTo(e.target.value)}
              />
              <TextField
                label="Автор отзыва"
                value={author}
                onChange={(e) => setAuthor(e.target.value)}
              />
              <TextField
                select
                label="Тональность"
                value={sentiment}
                onChange={(e) => setSentiment(e.target.value)}
                sx={{ minWidth: 150 }}
              >
                <MenuItem value="">Все</MenuItem>
                {["positive", "neutral", "negative", "unknown"].map((x) => (
                  <MenuItem key={x} value={x}>
                    {labels[x]}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                select
                label="Источник"
                value={source}
                onChange={(e) => setSource(e.target.value)}
                sx={{ minWidth: 145 }}
              >
                <MenuItem value="all">Все</MenuItem>
                {["local", "hackernews", "reddit"].map((x) => (
                  <MenuItem key={x} value={x}>
                    {labels[x]}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
            <Button variant="contained" disabled={busy} onClick={load}>
              Применить фильтры
            </Button>
          </Stack>
        </CardContent>
      </Card>
      {error && <Alert severity="error">{error}</Alert>}
      {busy && <Typography>Обновление данных...</Typography>}
      {data && (
        <>
          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: { xs: "1fr", md: "1fr 1fr 1fr" },
              gap: 2,
            }}
          >
            {[
              [data.total_reviews, "Всего отзывов и комментариев"],
              [data.rated_reviews, "Отзывов с оценкой"],
              [
                data.average_rating === null
                  ? "—"
                  : data.average_rating.toFixed(2) + " / 5",
                "Средняя оценка",
              ],
            ].map(([value, label]) => (
              <Card key={label}>
                <CardContent>
                  <Typography color="text.secondary">{label}</Typography>
                  <Typography variant="h3" fontWeight={600}>
                    {value}
                  </Typography>
                </CardContent>
              </Card>
            ))}
          </Box>
          {data.total_reviews === 0 ? (
            <Alert severity="info">Нет данных для выбранных фильтров.</Alert>
          ) : (
            <>
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
                  gap: 2,
                }}
              >
                <Card>
                  <CardContent>
                    <Typography variant="h6">
                      Распределение тональности
                    </Typography>
                    <ResponsiveContainer width="100%" height={280}>
                      <PieChart>
                        <Pie
                          data={data.sentiment_distribution.map((x) => ({
                            ...x,
                            label: labels[x.name],
                          }))}
                          dataKey="value"
                          nameKey="label"
                          outerRadius={90}
                          label
                        >
                          {data.sentiment_distribution.map((x) => (
                            <Cell key={x.name} fill={color[x.name] || "#999"} />
                          ))}
                        </Pie>
                        <Legend />
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent>
                    <Typography variant="h6">Динамика обсуждений</Typography>
                    <ResponsiveContainer width="100%" height={280}>
                      <LineChart data={data.timeline}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Line
                          type="monotone"
                          dataKey="count"
                          name="Количество"
                          stroke="#2457a7"
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              </Box>
              <Card>
                <CardContent>
                  <Typography variant="h6">
                    Наиболее обсуждаемые публикации
                  </Typography>
                  <ResponsiveContainer
                    width="100%"
                    height={Math.max(220, data.top_publications.length * 55)}
                  >
                    <BarChart
                      data={data.top_publications.map((p) => ({
                        ...p,
                        short:
                          p.title.length > 35
                            ? p.title.slice(0, 35) + "…"
                            : p.title,
                      }))}
                      layout="vertical"
                    >
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis type="number" allowDecimals={false} />
                      <YAxis type="category" dataKey="short" width={210} />
                      <Tooltip
                        labelFormatter={(_, payload) =>
                          payload?.[0]?.payload?.title || ""
                        }
                      />
                      <Bar dataKey="count" name="Количество" fill="#2457a7" />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" },
                  gap: 2,
                }}
              >
                <Card>
                  <CardContent>
                    <Typography variant="h6">
                      Активные авторы отзывов
                    </Typography>
                    {data.top_authors.map((x, i) => (
                      <Stack
                        key={i}
                        direction="row"
                        justifyContent="space-between"
                        sx={{ py: 1, borderBottom: "1px solid #e8edf5" }}
                      >
                        <Typography>
                          {x.name} · {labels[x.source]}
                        </Typography>
                        <Typography fontWeight={600}>{x.count}</Typography>
                      </Stack>
                    ))}
                  </CardContent>
                </Card>
                <Card>
                  <CardContent>
                    <Typography variant="h6">Источники</Typography>
                    {data.sources.map((x) => (
                      <Stack
                        key={x.name}
                        direction="row"
                        justifyContent="space-between"
                        sx={{ py: 1 }}
                      >
                        <Typography>{labels[x.name]}</Typography>
                        <Typography fontWeight={600}>{x.count}</Typography>
                      </Stack>
                    ))}
                    <Typography variant="h6" sx={{ mt: 2 }}>
                      Теги
                    </Typography>
                    {data.top_tags.map((t) => (
                      <span className="tag" key={t.name}>
                        {t.name} ({t.count})
                      </span>
                    ))}
                  </CardContent>
                </Card>
              </Box>
              <Card>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 2 }}>
                    Облако ключевых слов
                  </Typography>
                  <Box
                    sx={{
                      display: "flex",
                      flexWrap: "wrap",
                      gap: 1.5,
                      alignItems: "center",
                      justifyContent: "center",
                      py: 2,
                    }}
                  >
                    {data.keywords.map((w) => (
                      <Typography
                        key={w.name}
                        title={String(w.count)}
                        sx={{
                          fontSize:
                            14 +
                            Math.round(
                              (22 * w.count) / (data.keywords[0]?.count || 1),
                            ),
                          color: "#2457a7",
                          fontWeight: 600,
                        }}
                      >
                        {w.name}
                      </Typography>
                    ))}
                  </Box>
                </CardContent>
              </Card>
            </>
          )}
        </>
      )}
    </Stack>
  );
}
