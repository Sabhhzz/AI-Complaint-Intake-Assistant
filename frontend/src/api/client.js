import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

export async function sendChatMessage(message, currentForm, currentRisk) {
  const res = await axios.post(`${API_BASE}/chat`, {
    message,
    current_form: currentForm,
    current_risk: currentRisk,
  });
  return res.data;
}

export async function uploadDocument(file, currentForm, currentRisk) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("current_form", JSON.stringify(currentForm));
  formData.append("current_risk", JSON.stringify(currentRisk));

  const res = await axios.post(`${API_BASE}/upload`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function saveComplaint(form, risk) {
  const res = await axios.post(`${API_BASE}/complaints/save`, { form, risk });
  return res.data;
}
