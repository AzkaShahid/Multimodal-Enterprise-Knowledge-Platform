
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import { Toaster } from "react-hot-toast";

import { AuthProvider } from "./context/AuthContext";

import ProtectedRoute from "./components/ProtectedRoute";
import Layout from "./components/Layout";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Assistant from "./pages/Assistant";
import Documents from "./pages/Documents";
import AccessControl from "./pages/AccessControl";
import AuditLogs from "./pages/AuditLogs";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Toaster
          position="top-right"
          toastOptions={{
            duration: 4000,
            style: {
              fontSize: "13px",
              borderRadius: "9px",
            },
          }}
        />

        <Routes>
          <Route path="/login" element={<Login />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<Layout />}>
              <Route index element={<Dashboard />} />

              <Route
                path="assistant"
                element={<Assistant />}
              />

              <Route
                path="documents"
                element={<Documents />}
              />

              <Route
                element={
                  <ProtectedRoute roles={["ADMIN"]} />
                }
              >
                <Route
                  path="access"
                  element={<AccessControl />}
                />

                <Route
                  path="audit"
                  element={<AuditLogs />}
                />
              </Route>
            </Route>
          </Route>

          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
