import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://127.0.0.1:8000",
  timeout: 120000,
  headers: {
    "Content-Type": "application/json",
  },
});

export async function checkHealth() {
  const response = await api.get("/health");
  return response.data;
}

export async function startConversation(awb, apiKey) {
  const response = await api.post(
    "/api/eval/conversations",
    {
      awb: awb.trim(),
      tms_api_key: apiKey.trim(),
    }
  );

  return response.data;
}

export async function sendMessage(conversationId, text) {
  const response = await api.post(
    `/api/eval/conversations/${encodeURIComponent(conversationId)}/messages`,
    { text }
  );

  return response.data;
}

export async function getDashboard(apiKey) {
  const response = await api.get("/api/ops/dashboard", {
    headers: {
      Authorization: `Bearer ${apiKey.trim()}`,
    },
  });

  return response.data;
}

export async function getConversationDetails(id, apiKey) {
  const response = await api.get(
    `/api/ops/conversations/${encodeURIComponent(id)}`,
    {
      headers: {
        Authorization: `Bearer ${apiKey.trim()}`,
      },
    }
  );

  return response.data;
}

export async function takeOverConversation(id, apiKey) {
  const response = await api.post(
    `/api/ops/conversations/${encodeURIComponent(id)}/takeover`,
    {},
    {
      headers: {
        Authorization: `Bearer ${apiKey.trim()}`,
      },
    }
  );

  return response.data;
}

export async function sendOperatorReply(id, text, apiKey) {
  const response = await api.post(
    `/api/ops/conversations/${encodeURIComponent(id)}/reply`,
    { text },
    {
      headers: {
        Authorization: `Bearer ${apiKey.trim()}`,
      },
    }
  );

  return response.data;
}

export async function getCustomerUpdates(
  conversationId,
  customerToken
) {
  const response = await api.get(
    `/api/eval/conversations/${encodeURIComponent(conversationId)}/updates`,
    {
      headers: {
        Authorization: `Bearer ${customerToken}`,
      },
    }
  );

  return response.data;
}
