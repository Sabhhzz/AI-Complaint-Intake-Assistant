import ComplaintForm from "./components/ComplaintForm";
import AICopilot from "./components/AICopilot";

export default function App() {
  return (
    <div
      style={{
        height: "100vh",
        background: "var(--bg)",
        padding: 20,
        display: "grid",
        gridTemplateColumns: "1fr 1fr",
        gap: 20,
      }}
    >
      <ComplaintForm />
      <AICopilot />
    </div>
  );
}
