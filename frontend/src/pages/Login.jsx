
import { useState } from "react";
import {
  Navigate,
  useNavigate,
} from "react-router-dom";

import {
  Network,
  Database,
  ShieldCheck,
  BrainCircuit,
  ArrowRight,
  Eye,
  EyeOff,
  LoaderCircle,
} from "lucide-react";

import toast from "react-hot-toast";

import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../api/client";
import { Loading } from "../components/UI";

export default function Login() {
  const {
    login,
    user,
    loading,
  } = useAuth();

  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] =
    useState(false);

  const [busy, setBusy] = useState(false);

  if (loading) return <Loading />;

  if (user) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setBusy(true);

    try {
      await login(email, password);

      toast.success("Welcome to Nexus AI");

      navigate("/", { replace: true });
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <section className="login-brand-panel">
        <div className="brand light-brand">
          <div className="brand-icon">
            <Network size={25} />
          </div>

          <div>
            <h2>NEXUS AI</h2>
            <small>ENTERPRISE INTELLIGENCE</small>
          </div>
        </div>

        <div className="login-intro">
          <span className="eyebrow">
            CONNECTED KNOWLEDGE
          </span>

          <h1>
            Your knowledge.
            <br />
            More intelligent.
          </h1>

          <p>
            A unified workspace for enterprise
            documents, intelligent retrieval,
            machine learning and secure AI reasoning.
          </p>

          <div className="login-features">
            <div>
              <Database />
              Multimodal knowledge management
            </div>

            <div>
              <BrainCircuit />
              Evidence-grounded AI assistance
            </div>

            <div>
              <ShieldCheck />
              Document-level access control
            </div>
          </div>
        </div>

        <small>
          NEXUS AI · Multimodal Enterprise Platform
        </small>
      </section>

      <section className="login-form-panel">
        <form
          className="login-form"
          onSubmit={handleSubmit}
        >
          <span className="eyebrow">
            SECURE WORKSPACE
          </span>

          <h2>Welcome back</h2>

          <p>
            Sign in with your enterprise account.
          </p>

          <label>
            Email address

            <input
              type="email"
              placeholder="you@company.com"
              value={email}
              onChange={(e) =>
                setEmail(e.target.value)
              }
              autoComplete="username"
              required
            />
          </label>

          <label>
            Password

            <div className="password-field">
              <input
                type={
                  showPassword
                    ? "text"
                    : "password"
                }
                value={password}
                onChange={(e) =>
                  setPassword(e.target.value)
                }
                placeholder="Enter your password"
                autoComplete="current-password"
                required
              />

              <button
                type="button"
                className="icon-btn"
                aria-label="Toggle password visibility"
                onClick={() =>
                  setShowPassword(!showPassword)
                }
              >
                {showPassword
                  ? <EyeOff size={18} />
                  : <Eye size={18} />}
              </button>
            </div>
          </label>

          <button
            className="btn btn-primary login-submit"
            disabled={busy}
          >
            {busy ? (
              <LoaderCircle
                size={18}
                className="animate-spin"
              />
            ) : (
              <>
                Sign in
                <ArrowRight size={18} />
              </>
            )}
          </button>

          <div className="login-security">
            <ShieldCheck size={17} />

            Access is restricted to authorized
            enterprise accounts.
          </div>
        </form>
      </section>
    </div>
  );
}
