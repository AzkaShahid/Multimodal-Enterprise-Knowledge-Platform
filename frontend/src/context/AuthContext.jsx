
import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import {
  login as loginApi,
  getCurrentUser,
} from "../api/nexusApi";

import { TOKEN_KEY } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  function logout() {
    sessionStorage.removeItem(TOKEN_KEY);
    setUser(null);
  }

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        if (sessionStorage.getItem(TOKEN_KEY)) {
          const profile = await getCurrentUser();

          if (active) setUser(profile);
        }
      } catch {
        sessionStorage.removeItem(TOKEN_KEY);
      } finally {
        if (active) setLoading(false);
      }
    }

    initialize();

    window.addEventListener(
      "nexus:unauthorized",
      logout
    );

    return () => {
      active = false;

      window.removeEventListener(
        "nexus:unauthorized",
        logout
      );
    };
  }, []);

  async function login(email, password) {
    const response = await loginApi(email, password);

    sessionStorage.setItem(
      TOKEN_KEY,
      response.access_token
    );

    try {
      const profile = await getCurrentUser();

      setUser(profile);

      return profile;
    } catch (error) {
      logout();
      throw error;
    }
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        logout,
        isAdmin: user?.role === "ADMIN",
        canManage: ["ADMIN", "MANAGER"].includes(
          user?.role
        ),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  return useContext(AuthContext);
}
