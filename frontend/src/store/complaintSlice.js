import { createSlice } from "@reduxjs/toolkit";

const emptyForm = {
  complaint_source: null,
  customer_name: null,
  product_name: null,
  product_strength_grade: null,
  batch_lot_number: null,
  manufacturing_date: null,
  expiry_date: null,
  quantity_affected: null,
  complaint_type: null,
  complaint_date: null,
  complaint_description: null,
  initial_severity: null,
  priority: null,
};

const emptyRisk = {
  ai_severity: null,
  next_action: null,
  reasoning: null,
  suggested_root_cause: null,
  capa_recommendation: null,
  summary: null,
};

const emptyCompleteness = {
  is_complete: undefined,
  missing_fields: [],
  note: null,
};

const emptyDuplicate = {
  is_duplicate: false,
  matched_complaint_id: null,
  matched_date: null,
  note: null,
};

const initialState = {
  form: emptyForm,
  risk: emptyRisk,
  completeness: emptyCompleteness,
  duplicate: emptyDuplicate,
  messages: [
    {
      role: "assistant",
      text: "Upload a complaint document or paste text above. I will automatically extract the details and populate the form for you.",
    },
  ],
  isLoading: false,
  progressPercent: 0,
};

const complaintSlice = createSlice({
  name: "complaint",
  initialState,
  reducers: {
    startRequest(state) {
      state.isLoading = true;
      state.progressPercent = 10;
    },
    requestProgress(state, action) {
      state.progressPercent = action.payload;
    },
    applyResponse(state, action) {
      const { updated_form, updated_risk, completeness, assistant_reply, intent } = action.payload;
      // chit-chat, off-topic and "no data found" replies must never touch the form
      if (["new_complaint", "edit", "document"].includes(intent)) {
        state.form = updated_form;
        state.risk = updated_risk;
        state.completeness = completeness || emptyCompleteness;
      }
      state.messages.push({ role: "assistant", text: assistant_reply });
      state.isLoading = false;
      state.progressPercent = 100;
    },
    requestFailed(state, action) {
      state.isLoading = false;
      state.progressPercent = 0;
      state.messages.push({
        role: "assistant",
        text: `Something went wrong: ${action.payload}. Please try again.`,
      });
    },
    addUserMessage(state, action) {
      state.messages.push({ role: "user", text: action.payload });
    },
    resetForm(state) {
      state.form = emptyForm;
      state.risk = emptyRisk;
      state.completeness = emptyCompleteness;
      state.duplicate = emptyDuplicate;
      state.messages = initialState.messages;
      state.progressPercent = 0;
    },
    // manual override, used only if the user explicitly wants to hand-edit
    // (the assignment says the LEFT form must not be filled manually via
    // typing complaint data in - but the Save button still needs the ability
    // to persist whatever the AI has already filled in)
  },
});

export const {
  startRequest,
  requestProgress,
  applyResponse,
  requestFailed,
  addUserMessage,
  resetForm,
} = complaintSlice.actions;

export default complaintSlice.reducer;
