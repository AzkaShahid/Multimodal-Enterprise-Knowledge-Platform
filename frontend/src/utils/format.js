
export const DEPARTMENTS = [
  "HR",
  "Finance",
  "IT",
  "Legal",
  "Operations",
  "Sales",
  "General",
];

export function formatDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleString();
}

export function formatBytes(bytes = 0) {
  if (bytes < 1024) return `${bytes} B`;

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatConfidence(value) {
  if (value === null || value === undefined) {
    return "—";
  }

  return `${(value * 100).toFixed(1)}%`;
}

export function chartData(object = {}) {
  return Object.entries(object).map(
    ([name, value]) => ({ name, value })
  );
}

export function initials(name = "") {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}
