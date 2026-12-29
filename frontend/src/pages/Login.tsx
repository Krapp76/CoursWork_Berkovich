import { useState } from "react";
import {
  Alert,
  Button,
  Card,
  CardContent,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../store/AuthContext";
import { api, errorMessage } from "../api";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const auth = useAuth();
  const submit = async () => {
    try {
      if (register)
        await api.post("/auth/register", { email, full_name: name, password });
      const form = new URLSearchParams();
      form.set("username", email);
      form.set("password", password);
      const result = await api.post("/auth/login", form, {
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
      });
      await auth.login(result.data.access_token);
      navigate("/");
    } catch (error) {
      setError(errorMessage(error));
    }
  };
  return (
    <Card sx={{ maxWidth: 480, mx: "auto" }}>
      <CardContent>
        <Stack spacing={2}>
          <Typography variant="h5">
            {register ? "Регистрация" : "Вход"}
          </Typography>
          {error && <Alert severity="error">{error}</Alert>}
          {register && (
            <TextField
              label="Имя"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          )}
          <TextField
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <TextField
            label="Пароль"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <Button variant="contained" onClick={submit}>
            {register ? "Создать аккаунт" : "Войти"}
          </Button>
          <Button onClick={() => setRegister(!register)}>
            {register ? "Уже есть аккаунт? Войти" : "Создать аккаунт"}
          </Button>
        </Stack>
      </CardContent>
    </Card>
  );
}
