
import { useEffect } from "react";

import {
  LoaderCircle,
  Inbox,
  AlertCircle,
  X,
} from "lucide-react";

export function PageHeader({
  title,
  description,
  children,
}) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>

      <div className="header-actions">
        {children}
      </div>
    </div>
  );
}

export function Loading({
  text = "Loading...",
}) {
  return (
    <div className="loading-state">
      <LoaderCircle
        size={26}
        className="animate-spin"
      />
      <p>{text}</p>
    </div>
  );
}

export function ErrorState({ message, retry }) {
  return (
    <div className="empty-state">
      <AlertCircle size={30} />
      <h3>Unable to load data</h3>
      <p>{message}</p>

      {retry && (
        <button
          className="btn btn-secondary"
          onClick={retry}
        >
          Try again
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title = "Nothing here yet",
  description,
}) {
  return (
    <div className="empty-state">
      <Inbox size={32} />
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

export function StatusBadge({ value }) {
  const status = value || "UNKNOWN";

  const tone = [
    "READY",
    "ANSWERED",
    "HEALTHY",
    "COMPANY",
    "ACTIVE",
  ].includes(status)
    ? "green"
    : [
        "FAILED",
        "GENERATION_FAILED",
        "DELETING",
      ].includes(status)
    ? "red"
    : [
        "PROCESSING",
        "PARTIAL",
        "INSUFFICIENT_EVIDENCE",
      ].includes(status)
    ? "amber"
    : "neutral";

  return (
    <span className={`status-badge ${tone}`}>
      {status.replaceAll("_", " ")}
    </span>
  );
}

export function Modal({
  title,
  onClose,
  children,
  busy = false,
}) {
  useEffect(() => {
    function handleKey(event) {
      if (event.key === "Escape" && !busy) {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKey);

    return () => {
      window.removeEventListener(
        "keydown",
        handleKey
      );
    };
  }, [onClose, busy]);

  return (
    <div className="modal-overlay">
      <section
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="modal-header">
          <h2>{title}</h2>

          <button
            className="icon-btn"
            aria-label="Close"
            disabled={busy}
            onClick={onClose}
          >
            <X size={20} />
          </button>
        </div>

        {children}
      </section>
    </div>
  );
}

export function MetricCard({
  title,
  value,
  icon: Icon,
  tone = "purple",
  description,
}) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${tone}`}>
        <Icon size={20} />
      </div>

      <p>{title}</p>
      <h2>{value}</h2>
      <small>{description}</small>
    </div>
  );
}
