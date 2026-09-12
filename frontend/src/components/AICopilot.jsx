import { useState, useRef } from "react";
import { useSelector, useDispatch } from "react-redux";
import { sendChatMessage, uploadDocument } from "../api/client";
import {
  startRequest,
  applyResponse,
  requestFailed,
  addUserMessage,
} from "../store/complaintSlice";

const severityColor = {
  Critical: "var(--critical)",
  Major: "var(--major)",
  Minor: "var(--minor)",
};

const FIELD_LABELS = {
  customer_name: "Customer name",
  product_name: "Product name",
  batch_lot_number: "Batch / lot number",
  quantity_affected: "Quantity affected",
  complaint_type: "Complaint type",
  complaint_description: "Complaint description",
};

function CompletenessCard({ completeness, fieldLabels }) {
  const { is_complete, missing_fields = [], note } = completeness || {};

  // Don't render anything until the AI has actually run once
  if (
    !completeness ||
    (is_complete === undefined && missing_fields.length === 0 && !note)
  ) {
    return null;
  }

  if (is_complete) {
    return (
      <div className="completeness-card completeness-card--complete">
        <div className="completeness-card__header">
          <span className="completeness-card__icon">✓</span>
          <span className="completeness-card__title">Complete</span>
        </div>
        <p className="completeness-card__text">
          All critical fields are present and consistent.
        </p>
      </div>
    );
  }

  return (
    <div className="completeness-card completeness-card--incomplete">
      <div className="completeness-card__header">
        <span className="completeness-card__icon">!</span>
        <span className="completeness-card__title">Missing information</span>
      </div>
      {missing_fields.length > 0 && (
        <ul className="completeness-card__list">
          {missing_fields.map((field) => (
            <li key={field}>{fieldLabels[field] || field}</li>
          ))}
        </ul>
      )}
      {note && <p className="completeness-card__note">{note}</p>}
    </div>
  );
}

function DuplicateWarningCard({ duplicate }) {
  if (!duplicate?.is_duplicate) return null;

  return (
    <div
      style={{
        border: "1px solid #fecaca",
        borderRadius: 10,
        padding: 14,
        background: "#fef2f2",
        marginBottom: 12,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 6,
          marginBottom: 4,
        }}
      >
        <span style={{ fontSize: 13, fontWeight: 700, color: "#b91c1c" }}>
          ⚠ Possible duplicate
        </span>
      </div>
      <p style={{ fontSize: 12.5, color: "#991b1b", margin: 0 }}>
        {duplicate.note}
      </p>
    </div>
  );
}

export default function AICopilot() {
  const { form, risk, messages, isLoading, completeness, duplicate } =
    useSelector((s) => s.complaint);
  const dispatch = useDispatch();
  const [input, setInput] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef(null);

  async function handleSend() {
    if (!input.trim() || isLoading) return;
    const msg = input.trim();
    setInput("");
    dispatch(addUserMessage(msg));
    dispatch(startRequest());
    try {
      const data = await sendChatMessage(msg, form, risk);
      dispatch(applyResponse(data));
    } catch (e) {
      dispatch(requestFailed(e.message || "request failed"));
    }
  }

  async function handleFile(file) {
    if (!file) return;
    dispatch(addUserMessage(`📎 Uploaded: ${file.name}`));
    dispatch(startRequest());
    try {
      const data = await uploadDocument(file, form, risk);
      dispatch(applyResponse(data));
    } catch (e) {
      dispatch(requestFailed(e.message || "upload failed"));
    }
  }

  return (
    <div
      style={{
        background: "var(--panel)",
        borderRadius: 12,
        border: "1px solid var(--border)",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: "18px 22px 14px",
          borderBottom: "1px solid var(--border)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 15.5, fontWeight: 700 }}>
            AI Complaint Intake Assistant
          </span>
          <span
            style={{
              fontSize: 10,
              fontWeight: 700,
              color: "var(--accent)",
              background: "var(--accent-soft)",
              padding: "2px 7px",
              borderRadius: 4,
              letterSpacing: 0.4,
            }}
          >
            BETA
          </span>
        </div>
      </div>

      {/* Upload dropzone */}
      <div style={{ padding: "16px 22px 0" }}>
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            handleFile(e.dataTransfer.files[0]);
          }}
          onClick={() => fileInputRef.current?.click()}
          style={{
            border: `1.5px dashed ${dragOver ? "var(--accent)" : "var(--border)"}`,
            borderRadius: 10,
            padding: "20px 16px",
            textAlign: "center",
            cursor: "pointer",
            background: dragOver ? "var(--accent-soft)" : "#fafbfc",
            transition: "all 0.15s ease",
          }}
        >
          <div style={{ fontSize: 13.5, color: "var(--text)" }}>
            Drag &amp; drop complaint document here
          </div>
          <div
            style={{ fontSize: 12.5, color: "var(--text-muted)", marginTop: 3 }}
          >
            or{" "}
            <span style={{ color: "var(--accent)", fontWeight: 600 }}>
              click to browse
            </span>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.eml,.docx"
            style={{ display: "none" }}
            onChange={(e) => handleFile(e.target.files[0])}
          />
        </div>
        <div
          style={{
            fontSize: 11.5,
            color: "var(--text-faint)",
            marginTop: 8,
            textAlign: "center",
          }}
        >
          Supported: PDF, DOCX, TXT, EML &middot; Max 10MB
        </div>
      </div>

      {isLoading && (
        <div style={{ padding: "12px 22px 0" }}>
          <div
            style={{
              fontSize: 11.5,
              fontWeight: 600,
              color: "var(--text-muted)",
              marginBottom: 5,
            }}
          >
            PROCESSING...
          </div>
          <div
            style={{
              height: 4,
              background: "var(--accent-soft)",
              borderRadius: 2,
              overflow: "hidden",
            }}
          >
            <div
              className="progress-bar"
              style={{ height: "100%", background: "var(--accent)" }}
            />
          </div>
        </div>
      )}

      {/* Risk assessment card - only shows once AI has reasoned about it */}
      {risk.ai_severity && (
        <div style={{ padding: "16px 22px 0" }}>
          <div
            style={{
              border: "1px solid var(--border)",
              borderRadius: 10,
              padding: 14,
              background: "#fafbfc",
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: 8,
              }}
            >
              <span
                style={{
                  fontSize: 12,
                  fontWeight: 700,
                  color: "var(--text-muted)",
                }}
              >
                AI RISK ASSESSMENT
              </span>
              <span
                style={{
                  fontSize: 11.5,
                  fontWeight: 700,
                  color: severityColor[risk.ai_severity] || "var(--text)",
                }}
              >
                {risk.ai_severity}
              </span>
            </div>
            {risk.summary && (
              <div
                style={{
                  fontSize: 13,
                  marginBottom: 8,
                  fontStyle: "italic",
                  color: "var(--text)",
                }}
              >
                {risk.summary}
              </div>
            )}
            {risk.next_action && (
              <div style={{ fontSize: 13, marginBottom: 6 }}>
                <strong>Next action:</strong> {risk.next_action}
              </div>
            )}
            {risk.reasoning && (
              <div
                style={{
                  fontSize: 12.5,
                  color: "var(--text-muted)",
                  marginBottom: 6,
                }}
              >
                {risk.reasoning}
              </div>
            )}
            {risk.suggested_root_cause && (
              <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                <strong>Likely root cause:</strong> {risk.suggested_root_cause}
              </div>
            )}
            {risk.capa_recommendation && (
              <div
                style={{
                  fontSize: 12.5,
                  color: "var(--text-muted)",
                  marginTop: 4,
                }}
              >
                <strong>CAPA suggestion:</strong> {risk.capa_recommendation}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Duplicate warning + completeness checklist cards - sit right below the risk assessment card */}
      {risk.ai_severity && (
        <div style={{ padding: "16px 22px 0" }}>
          <DuplicateWarningCard duplicate={duplicate} />
          <CompletenessCard
            completeness={completeness}
            fieldLabels={FIELD_LABELS}
          />
        </div>
      )}

      {/* Chat log */}
      <div style={{ flex: 1, overflowY: "auto", padding: "16px 22px" }}>
        <div
          style={{
            fontSize: 12,
            fontWeight: 700,
            color: "var(--text-muted)",
            marginBottom: 10,
          }}
        >
          AI ASSISTANT
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {messages.map((m, i) => (
            <div
              key={i}
              style={{
                alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                maxWidth: "88%",
                background: m.role === "user" ? "var(--accent)" : "#f2f4f7",
                color: m.role === "user" ? "#fff" : "var(--text)",
                padding: "9px 13px",
                borderRadius: 12,
                fontSize: 13.5,
                lineHeight: 1.45,
              }}
            >
              {m.text}
            </div>
          ))}
        </div>
      </div>

      {/* Input */}
      <div
        style={{ padding: "14px 22px", borderTop: "1px solid var(--border)" }}
      >
        <div style={{ display: "flex", gap: 8 }}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask me anything about this complaint..."
            disabled={isLoading}
            style={{
              flex: 1,
              border: "1px solid var(--border)",
              borderRadius: 8,
              padding: "10px 14px",
              fontSize: 13.5,
              outline: "none",
            }}
          />
          <button
            onClick={handleSend}
            disabled={isLoading || !input.trim()}
            style={{
              width: 40,
              height: 40,
              borderRadius: 8,
              border: "none",
              background: "var(--accent)",
              color: "#fff",
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              flexShrink: 0,
            }}
          >
            ➤
          </button>
        </div>
        <div
          style={{
            fontSize: 10.5,
            color: "var(--text-faint)",
            marginTop: 6,
            textAlign: "center",
          }}
        >
          AI responses may contain errors. Please verify information.
        </div>
      </div>
    </div>
  );
}
