import {
  AppBar,
  Toolbar,
  Typography,
  Button,
  Container,
  Stack,
} from "@mui/material";
import { Link, Routes, Route } from "react-router-dom";
import Catalog from "./pages/Catalog";
import { lazy, Suspense } from "react";
const Dashboard = lazy(() => import("./pages/Dashboard"));
import Login from "./pages/Login";
import PublicationPage from "./pages/Publication";
import MyReviews from "./pages/MyReviews";
import Moderation from "./pages/Moderation";
import { AuthProvider, useAuth } from "./store/AuthContext";

function Navigation() {
  const { user, logout } = useAuth();
  return (
    <>
      <AppBar position="static" elevation={0}>
        <Toolbar sx={{ flexWrap: "wrap", gap: 1 }}>
          <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700 }}>
            Scientific Reviews
          </Typography>
          <Button color="inherit" component={Link} to="/">
            Каталог
          </Button>
          <Button color="inherit" component={Link} to="/dashboard">
            Аналитика
          </Button>
          {user && (
            <Button color="inherit" component={Link} to="/my-reviews">
              Мои отзывы
            </Button>
          )}
          {user && ["moderator", "admin"].includes(user.role) && (
            <Button color="inherit" component={Link} to="/moderation">
              Модерация
            </Button>
          )}
          {user ? (
            <Stack direction="row" alignItems="center">
              <Typography variant="body2">{user.full_name}</Typography>
              <Button color="inherit" onClick={logout}>
                Выйти
              </Button>
            </Stack>
          ) : (
            <Button color="inherit" component={Link} to="/login">
              Войти
            </Button>
          )}
        </Toolbar>
      </AppBar>
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <Routes>
          <Route path="/" element={<Catalog />} />
          <Route path="/publications/:id" element={<PublicationPage />} />
          <Route
            path="/dashboard"
            element={
              <Suspense
                fallback={<Typography>Загрузка аналитики...</Typography>}
              >
                <Dashboard />
              </Suspense>
            }
          />
          <Route path="/login" element={<Login />} />
          <Route path="/my-reviews" element={<MyReviews />} />
          <Route path="/moderation" element={<Moderation />} />
          <Route path="*" element={<Catalog />} />
        </Routes>
      </Container>
    </>
  );
}
export default function App() {
  return (
    <AuthProvider>
      <Navigation />
    </AuthProvider>
  );
}
