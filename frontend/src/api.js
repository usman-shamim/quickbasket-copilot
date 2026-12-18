export const API_BASE = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

function describeError(data, status) {
  if (data && data.detail) {
    if (typeof data.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data.detail)) {
      const parts = data.detail
        .map((item) => (item && item.msg ? item.msg : ""))
        .filter(Boolean);
      if (parts.length > 0) {
        return parts.join(" ");
      }
    }
  }
  return `The copilot API returned status ${status}. Check the backend and try again.`;
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body) {
    headers["Content-Type"] = "application/json";
  }
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new Error(
      `Cannot reach the copilot API at ${API_BASE}. Start the backend, then try again.`,
    );
  }
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    throw new Error(describeError(data, response.status));
  }
  return data;
}

export function sendChat(threadId, message) {
  return request("/chat", {
    method: "POST",
    body: JSON.stringify({ thread_id: threadId, message }),
  });
}

export function sendDecision(threadId, decision, reason) {
  return request("/approve", {
    method: "POST",
    body: JSON.stringify({ thread_id: threadId, decision, reason }),
  });
}

export function fetchPendingApprovals() {
  return request("/pending_approvals");
}

export function fetchRefunds() {
  return request("/refunds");
}

export function fetchTickets() {
  return request("/tickets");
}

export function fetchLogSummary() {
  return request("/logs/summary");
}
