import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchLogSummary,
  fetchPendingApprovals,
  fetchRefunds,
  fetchTickets,
  sendChat,
  sendDecision,
} from "./api.js";
import ChatConsole from "./components/ChatConsole.jsx";
import StaffDesk from "./components/StaffDesk.jsx";

function makeThreadId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `web-${crypto.randomUUID().slice(0, 8)}`;
  }
  return `web-${Math.random().toString(36).slice(2, 10)}`;
}

function makeMessageId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

function errorMessage(error, fallback) {
  return error instanceof Error && error.message ? error.message : fallback;
}

function createInitialDesk() {
  return {
    approvals: { status: "loading", items: [], error: null },
    refunds: { status: "loading", items: [], error: null },
    tickets: { status: "loading", items: [], error: null },
    summary: { status: "loading", data: null, error: null },
  };
}

function mergeListPart(previous, result) {
  if (result.status === "fulfilled") {
    return {
      status: "ok",
      items: Array.isArray(result.value) ? result.value : [],
      error: null,
    };
  }
  return {
    ...previous,
    status: "error",
    error: errorMessage(result.reason, "Could not load this data."),
  };
}

function mergeSummaryPart(previous, result) {
  if (result.status === "fulfilled") {
    return {
      status: "ok",
      data:
        result.value && typeof result.value === "object" ? result.value : {},
      error: null,
    };
  }
  return {
    ...previous,
    status: "error",
    error: errorMessage(result.reason, "Could not load the log summary."),
  };
}

function withoutKey(previous, key) {
  if (!(key in previous)) {
    return previous;
  }
  const next = { ...previous };
  delete next[key];
  return next;
}

export default function App() {
  const [threadId, setThreadId] = useState(makeThreadId);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState("");
  const [approval, setApproval] = useState(null);
  const [reasonDrafts, setReasonDrafts] = useState({});
  const [reasonErrors, setReasonErrors] = useState({});
  const [decisionStates, setDecisionStates] = useState({});
  const [deskNotice, setDeskNotice] = useState("");
  const [desk, setDesk] = useState(createInitialDesk);

  const activeThreadRef = useRef(threadId);
  activeThreadRef.current = threadId;
  const initialLoadRef = useRef(false);

  const refreshDesk = useCallback(async () => {
    setDesk((previous) => ({
      approvals: { ...previous.approvals, status: "loading", error: null },
      refunds: { ...previous.refunds, status: "loading", error: null },
      tickets: { ...previous.tickets, status: "loading", error: null },
      summary: { ...previous.summary, status: "loading", error: null },
    }));
    const [approvalsResult, refundsResult, ticketsResult, summaryResult] =
      await Promise.allSettled([
        fetchPendingApprovals(),
        fetchRefunds(),
        fetchTickets(),
        fetchLogSummary(),
      ]);
    setDesk((previous) => ({
      approvals: mergeListPart(previous.approvals, approvalsResult),
      refunds: mergeListPart(previous.refunds, refundsResult),
      tickets: mergeListPart(previous.tickets, ticketsResult),
      summary: mergeSummaryPart(previous.summary, summaryResult),
    }));
  }, []);

  useEffect(() => {
    if (initialLoadRef.current) {
      return;
    }
    initialLoadRef.current = true;
    void refreshDesk();
  }, [refreshDesk]);

  async function handleSend() {
    const text = draft.trim();
    if (!text || sending || approval) {
      return;
    }
    const requestThreadId = threadId;
    const temporaryId = makeMessageId();
    setChatError("");
    setSending(true);
    setDraft("");
    setMessages((previous) => [
      ...previous,
      { id: temporaryId, role: "customer", text },
    ]);
    try {
      const data = await sendChat(requestThreadId, text);
      if (activeThreadRef.current === requestThreadId) {
        if (data.reply) {
          setMessages((previous) => [
            ...previous,
            { id: makeMessageId(), role: "copilot", text: data.reply },
          ]);
        }
        if (data.needs_approval && data.approval) {
          setApproval({
            ...data.approval,
            thread_id: data.thread_id || requestThreadId,
          });
        } else {
          setApproval(null);
        }
      }
      void refreshDesk();
    } catch (error) {
      if (activeThreadRef.current === requestThreadId) {
        setMessages((previous) =>
          previous.filter((message) => message.id !== temporaryId),
        );
        setDraft(text);
        setChatError(errorMessage(error, "Could not send the message."));
      }
    } finally {
      setSending(false);
    }
  }

  function handleNewChat() {
    if (sending) {
      return;
    }
    setThreadId(makeThreadId());
    setMessages([]);
    setDraft("");
    setChatError("");
    setApproval(null);
    setDeskNotice("");
  }

  function handleReasonChange(threadKey, value) {
    setReasonDrafts((previous) => ({ ...previous, [threadKey]: value }));
    setReasonErrors((previous) => withoutKey(previous, threadKey));
  }

  async function handleDecision(threadKey, decision) {
    if (!threadKey) {
      return;
    }
    if (decisionStates[threadKey]?.busy) {
      return;
    }
    const reason = (reasonDrafts[threadKey] ?? "").trim();
    if (!reason) {
      setReasonErrors((previous) => ({
        ...previous,
        [threadKey]: "Enter a staff reason before deciding.",
      }));
      return;
    }
    setReasonErrors((previous) => withoutKey(previous, threadKey));
    setDeskNotice("");
    setDecisionStates((previous) => ({
      ...previous,
      [threadKey]: { busy: true, choice: decision, error: "" },
    }));
    try {
      const data = await sendDecision(threadKey, decision, reason);
      if (activeThreadRef.current === threadKey) {
        if (data.reply) {
          setMessages((previous) => [
            ...previous,
            { id: makeMessageId(), role: "copilot", text: data.reply },
          ]);
        }
        if (data.needs_approval && data.approval) {
          setApproval({
            ...data.approval,
            thread_id: data.thread_id || threadKey,
          });
        } else {
          setApproval(null);
        }
      }
      setReasonDrafts((previous) => withoutKey(previous, threadKey));
      setDecisionStates((previous) => ({
        ...previous,
        [threadKey]: { busy: false, choice: null, error: "" },
      }));
      setDeskNotice(
        decision === "approve"
          ? "Refund approved and logged."
          : "Refund rejected and logged.",
      );
      void refreshDesk();
    } catch (error) {
      setDecisionStates((previous) => ({
        ...previous,
        [threadKey]: {
          busy: false,
          choice: null,
          error: errorMessage(error, "Could not save the staff decision."),
        },
      }));
    }
  }

  const approvalThreadKey = approval
    ? approval.thread_id || threadId
    : threadId;
  const activeDecision = decisionStates[approvalThreadKey] || {};

  return (
    <div className="app-shell">
      <a className="skip-link" href="#staff-desk">
        Skip to staff desk
      </a>
      <header className="top-rail">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true">
            QB
          </span>
          <div>
            <h1 className="brand-title">
              QuickBasket <span className="brand-sub">Support desk</span>
            </h1>
            <p className="brand-meta">
              Karachi grocery support · staff workspace
            </p>
          </div>
        </div>
        <p className="rail-note">Guardrails on · refunds need approval</p>
      </header>

      <main className="desk-grid">
        <ChatConsole
          threadId={threadId}
          messages={messages}
          approval={approval}
          draft={draft}
          onDraftChange={setDraft}
          onSend={handleSend}
          sending={sending}
          chatError={chatError}
          onRetry={handleSend}
          onNewChat={handleNewChat}
          approvalReason={reasonDrafts[approvalThreadKey] ?? ""}
          onApprovalReasonChange={(value) =>
            handleReasonChange(approvalThreadKey, value)
          }
          approvalReasonError={reasonErrors[approvalThreadKey] || ""}
          onDecide={(decision) => {
            void handleDecision(approvalThreadKey, decision);
          }}
          decisionBusy={Boolean(activeDecision.busy)}
          decisionChoice={activeDecision.choice}
          decisionError={activeDecision.error || ""}
        />

        <aside id="staff-desk" className="desk-column" tabIndex={-1}>
          <StaffDesk
            desk={desk}
            onRefresh={() => {
              void refreshDesk();
            }}
            reasonDrafts={reasonDrafts}
            onReasonChange={handleReasonChange}
            reasonErrors={reasonErrors}
            decisionStates={decisionStates}
            onDecide={(threadKey, decision) => {
              void handleDecision(threadKey, decision);
            }}
            notice={deskNotice}
          />
        </aside>
      </main>
    </div>
  );
}
