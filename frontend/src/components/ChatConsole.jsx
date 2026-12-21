import ApprovalSlip from "./ApprovalSlip.jsx";

const SAMPLE_PROMPTS = [
  "Where is my order QB-1005?",
  "Can I get a refund for the milk in QB-1001?",
  "The rider was rude during delivery.",
];

export default function ChatConsole({
  threadId,
  messages,
  approval,
  draft,
  onDraftChange,
  onSend,
  sending,
  chatError,
  onRetry,
  onNewChat,
  approvalReason,
  onApprovalReasonChange,
  approvalReasonError,
  onDecide,
  decisionBusy,
  decisionChoice,
  decisionError,
}) {
  const canSend = !sending && !approval && draft.trim().length > 0;
  const composerDisabled = sending || Boolean(approval);

  function handleSubmit(event) {
    event.preventDefault();
    if (canSend) {
      onSend();
    }
  }

  function handleKeyDown(event) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      if (canSend) {
        onSend();
      }
    }
  }

  return (
    <section className="panel chat-panel" aria-labelledby="chat-heading">
      <header className="chat-header">
        <div>
          <h2 id="chat-heading" className="panel-title">
            Customer chat
          </h2>
          <p className="thread-line">
            Thread <code className="mono">{threadId}</code>
          </p>
        </div>
        <button
          type="button"
          className="btn btn--secondary btn--compact"
          onClick={onNewChat}
          disabled={sending}
        >
          New chat
        </button>
      </header>

      <div
        className="chat-messages"
        role="log"
        aria-live="polite"
        aria-relevant="additions"
        aria-label="Conversation"
      >
        {messages.length === 0 && !approval ? (
          <div className="chat-empty">
            <h3>Start with what the customer said</h3>
            <p>
              Order lookups, refund checks and tickets use the live store data.
              Every refund pauses for a staff decision.
            </p>
            <p className="sample-label">Sample customer messages</p>
            <div className="sample-list">
              {SAMPLE_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  className="sample-prompt"
                  onClick={() => onDraftChange(prompt)}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : null}

        {messages.map((message) => (
          <article
            key={message.id}
            className={`message message--${message.role}`}
          >
            <p className="message-role">
              {message.role === "customer" ? "Customer" : "Copilot"}
            </p>
            <p className="message-text">{message.text}</p>
          </article>
        ))}

        {sending ? (
          <p className="message-progress" role="status">
            <span className="spinner spinner--dark" aria-hidden="true"></span>
            Copilot is checking the store data…
          </p>
        ) : null}

        {approval ? (
          <ApprovalSlip
            approval={approval}
            threadId={approval.thread_id ?? threadId}
            reason={approvalReason}
            onReasonChange={onApprovalReasonChange}
            reasonError={approvalReasonError}
            onDecide={onDecide}
            busy={decisionBusy}
            busyChoice={decisionChoice}
            error={decisionError}
            idPrefix="chat-approval"
          />
        ) : null}
      </div>

      {chatError ? (
        <div className="inline-error chat-error" role="alert">
          <span>{chatError}</span>
          <button
            type="button"
            className="btn btn--secondary btn--compact"
            onClick={onRetry}
            disabled={sending || !draft.trim()}
          >
            Try again
          </button>
        </div>
      ) : null}

      <form className="composer" onSubmit={handleSubmit}>
        <label className="field-label" htmlFor="customer-message">
          Customer message
        </label>
        <textarea
          id="customer-message"
          name="customer-message"
          className="field-input composer-input"
          rows={3}
          value={draft}
          onChange={(event) => onDraftChange(event.target.value)}
          onKeyDown={handleKeyDown}
          autoComplete="off"
          placeholder={
            approval
              ? "Waiting for staff approval before more messages…"
              : sending
                ? "Sending to copilot…"
                : "Paste or type what the customer said. Enter sends, Shift+Enter adds a line…"
          }
          disabled={composerDisabled}
          aria-describedby="composer-note"
        />
        <div className="composer-actions">
          <p id="composer-note" className="guardrail-note">
            {approval
              ? "Waiting for staff approval. Approve or reject the refund above to continue."
              : "Personal data is masked before the model sees it. Refunds always need staff approval."}
          </p>
          <button type="submit" className="btn btn--primary" disabled={!canSend}>
            {sending ? (
              <span className="spinner" aria-hidden="true"></span>
            ) : null}
            {sending ? "Sending…" : "Send to copilot"}
          </button>
        </div>
      </form>
    </section>
  );
}
