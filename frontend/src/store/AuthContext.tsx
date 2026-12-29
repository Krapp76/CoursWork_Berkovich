import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { api, type User } from "../api";
type Auth = {
  user: User | null;
  loading: boolean;
  login: (token: string) => Promise<void>;
  logout: () => void;
};
const Context = createContext<Auth>({
  user: null,
  loading: true,
  login: async () => {},
  logout: () => {},
});
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const logout = () => {
    localStorage.removeItem("token");
    setUser(null);
  };
  const login = async (token: string) => {
    localStorage.setItem("token", token);
    try {
      const response = await api.get("/auth/me");
      setUser(response.data);
    } catch (e) {
      logout();
      throw e;
    }
  };
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (token)
      login(token)
        .catch(() => {})
        .finally(() => setLoading(false));
    else setLoading(false);
  }, []);
  return (
    <Context.Provider value={{ user, loading, login, logout }}>
      {children}
    </Context.Provider>
  );
}
export const useAuth = () => useContext(Context);
