export default function FormField({ label, value, unit }) {
  const isEmpty = value === null || value === undefined || value === "";
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <label
        style={{
          fontSize: 12.5,
          fontWeight: 600,
          color: "var(--text-muted)",
        }}
      >
        {label}
      </label>
      <div
        style={{
          border: "1px solid var(--border)",
          borderRadius: 8,
          padding: "9px 12px",
          fontSize: 14,
          color: isEmpty ? "var(--text-faint)" : "var(--text)",
          background: isEmpty ? "#fafbfc" : "#fff",
          minHeight: 20,
          fontStyle: isEmpty ? "italic" : "normal",
          transition: "background 0.3s ease",
        }}
      >
        {isEmpty ? "Awaiting AI extraction..." : `${value}${unit ? ` ${unit}` : ""}`}
      </div>
    </div>
  );
}
