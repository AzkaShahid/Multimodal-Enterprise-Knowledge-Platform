
import { useState } from "react";

import {
  NavLink,
  Outlet,
  useLocation,
} from "react-router-dom";

import {
  Network,
  LayoutDashboard,
  MessageSquareText,
  Files,
  ShieldCheck,
  Activity,
  LogOut,
  Menu,
  X,
  Circle,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import useApiData from "../hooks/useApiData";
import { getHealth } from "../api/nexusApi";
import { initials } from "../utils/format";

const navigation = [
  {
    to: "/",
    label: "Overview",
    icon: LayoutDashboard,
  },
  {
    to: "/assistant",
    label: "AI Assistant",
    icon: MessageSquareText,
  },
  {
    to: "/documents",
    label: "Documents",
    icon: Files,
  },
  {
    to: "/access",
    label: "Access Control",
    icon: ShieldCheck,
    admin: true,
  },
  {
    to: "/audit",
    label: "Audit Logs",
    icon: Activity,
    admin: true,
  },
];

export default function Layout() {
  const [open, setOpen] = useState(false);

  const { user, logout, isAdmin } = useAuth();

  const { data: health } = useApiData(getHealth);

  const location = useLocation();

  const currentPage = navigation.find(
    (item) => item.to === location.pathname
  );

  return (
    <div className="app-layout">
      {open && (
        <div
          className="mobile-overlay"
          onClick={() => setOpen(false)}
        />
      )}

      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">
            <Network size={24} />
          </div>

          <div>
            <h2>NEXUS AI</h2>
            <small>KNOWLEDGE PLATFORM</small>
          </div>

          <button
            className="icon-btn mobile-close"
            onClick={() => setOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <div className="workspace-label">
          WORKSPACE
        </div>

        <nav className="navigation">
          {navigation
            .filter(
              (item) => !item.admin || isAdmin
            )
            .map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `nav-link ${
                    isActive ? "active" : ""
                  }`
                }
              >
                <item.icon size={19} />
                {item.label}
              </NavLink>
            ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="workspace-info">
            <ShieldCheck size={19} />

            <div>
              <strong>Secure workspace</strong>
              <small>{user.department} department</small>
            </div>
          </div>

          <div className="sidebar-user">
            <div className="avatar">
              {initials(user.full_name)}
            </div>

            <div className="user-info">
              <strong>{user.full_name}</strong>
              <small>{user.role}</small>
            </div>

            <button
              className="icon-btn"
              title="Sign out"
              onClick={logout}
            >
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="icon-btn mobile-menu"
              onClick={() => setOpen(true)}
            >
              <Menu size={22} />
            </button>

            <span>Workspace</span>
            <span>/</span>
            <strong>
              {currentPage?.label || "Nexus AI"}
            </strong>
          </div>

          <div
            className={`system-status ${
              health?.status === "HEALTHY"
                ? "online"
                : ""
            }`}
          >
            <Circle size={8} fill="currentColor" />

            {health?.status === "HEALTHY"
              ? "API connected"
              : "API status unavailable"}
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
