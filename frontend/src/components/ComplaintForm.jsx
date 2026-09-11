import { useSelector, useDispatch } from "react-redux";
import FormField from "./FormField";
import { resetForm } from "../store/complaintSlice";
import { saveComplaint } from "../api/client";
import { useState } from "react";

const severityColor = {
  Critical: "var(--critical)",
  Major: "var(--major)",
  Minor: "var(--minor)",
};

function SectionTitle({ n, children }) {
  return (
    <div
      style={{
        fontSize: 12.5,
        fontWeight: 700,
        color: "var(--text-muted)",
        letterSpacing: 0.3,
        marginBottom: 14,
      }}
    >
      {n}. {children}
    </div>
  );
}

function Row({ children }) {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "1fr 1fr",
        gap: 16,
        marginBottom: 18,
      }}
    >
      {children}
    </div>
  );
}

export default function ComplaintForm() {
  const { form, risk } = useSelector((s) => s.complaint);
  const dispatch = useDispatch();
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState(null);

  const isEmpty = Object.values(form).every((v) => !v);

  async function handleSave() {
    setSaving(true);
    setSaveMsg(null);
    try {
      await saveComplaint(form, risk);
      setSaveMsg("Saved");
    } catch (e) {
      setSaveMsg("Save failed - is the backend running?");
    }
    setSaving(false);
    setTimeout(() => setSaveMsg(null), 3000);
  }

  return (
    <div
      style={{
        background: "var(--panel)",
        borderRadius: 12,
        border: "1px solid var(--border)",
        padding: "24px 28px",
        height: "100%",
        overflowY: "auto",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 4 }}>
        <div>
          <div style={{ fontSize: 19, fontWeight: 700 }}>Log Customer Complaint</div>
          <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginTop: 2 }}>
            API &amp; FDF Quality Assurance Module
          </div>
        </div>
        <div
          style={{
            fontSize: 11.5,
            fontWeight: 600,
            padding: "4px 10px",
            borderRadius: 20,
            background: isEmpty ? "#fef3e2" : "#eafbf1",
            color: isEmpty ? "#b45309" : "#087443",
            whiteSpace: "nowrap",
          }}
        >
          {isEmpty ? "Pending Triage" : "AI Populated"}
        </div>
      </div>

      <div style={{ height: 1, background: "var(--border)", margin: "18px 0 22px" }} />

      <SectionTitle n={1}>ORIGIN &amp; CUSTOMER DETAILS</SectionTitle>
      <Row>
        <FormField label="Complaint Source" value={form.complaint_source} />
        <FormField label="Customer Name" value={form.customer_name} />
      </Row>

      <SectionTitle n={2}>PRODUCT &amp; BATCH IDENTIFICATION</SectionTitle>
      <Row>
        <FormField label="Product Name" value={form.product_name} />
        <FormField label="Product Strength/Grade" value={form.product_strength_grade} />
      </Row>
      <Row>
        <FormField label="Batch/Lot Number" value={form.batch_lot_number} />
        <FormField label="Manufacturing Date" value={form.manufacturing_date} />
      </Row>
      <Row>
        <FormField label="Expiry Date" value={form.expiry_date} />
        <FormField label="Quantity Affected" value={form.quantity_affected} />
      </Row>

      <SectionTitle n={3}>COMPLAINT DETAILS</SectionTitle>
      <Row>
        <FormField label="Complaint Type" value={form.complaint_type} />
        <FormField label="Complaint Date" value={form.complaint_date} />
      </Row>
      <div style={{ marginBottom: 18 }}>
        <FormField label="Detailed Complaint Description" value={form.complaint_description} />
      </div>

      <SectionTitle n={4}>INITIAL ASSESSMENT &amp; PRIORITY</SectionTitle>
      <Row>
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <label style={{ fontSize: 12.5, fontWeight: 600, color: "var(--text-muted)" }}>
            Initial Severity
          </label>
          <div
            style={{
              border: "1px solid var(--border)",
              borderRadius: 8,
              padding: "9px 12px",
              fontSize: 14,
              fontWeight: form.initial_severity ? 600 : 400,
              color: form.initial_severity ? severityColor[form.initial_severity] : "var(--text-faint)",
              fontStyle: form.initial_severity ? "normal" : "italic",
              background: "#fff",
            }}
          >
            {form.initial_severity || "Awaiting AI extraction..."}
          </div>
        </div>
        <FormField label="Priority" value={form.priority} />
      </Row>

      <div style={{ display: "flex", gap: 12, marginTop: 24 }}>
        <button
          onClick={() => dispatch(resetForm())}
          style={{
            flex: "0 0 auto",
            padding: "10px 18px",
            borderRadius: 8,
            border: "1px solid var(--border)",
            background: "#fff",
            color: "var(--text)",
            fontSize: 13.5,
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          ↺ Reset Form
        </button>
        <button
          onClick={handleSave}
          disabled={isEmpty || saving}
          style={{
            flex: 1,
            padding: "10px 18px",
            borderRadius: 8,
            border: "none",
            background: isEmpty ? "#c7d2fe" : "var(--accent)",
            color: "#fff",
            fontSize: 13.5,
            fontWeight: 600,
            cursor: isEmpty || saving ? "not-allowed" : "pointer",
          }}
        >
          {saving ? "Saving..." : "✓ Save Complaint"}
        </button>
      </div>
      {saveMsg && (
        <div style={{ marginTop: 10, fontSize: 12.5, color: saveMsg === "Saved" ? "var(--minor)" : "var(--critical)" }}>
          {saveMsg}
        </div>
      )}
    </div>
  );
}
