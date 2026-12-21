import { formatPkr } from "../format.js";

export default function ApprovalSlip({
  approval,
  threadId,
  reason,
  onReasonChange,
  reasonError,
  onDecide,
  busy,
  busyChoice,
  error,
  idPrefix,
  inQueue = false,
}) {
  const inputId = `${idPrefix}-reason`;
  const reasonErrorId = `${idPrefix}-reason-error`;
  const decisionErrorId = `${idPrefix}-decision-error`;
  const describedBy =
    [reasonError ? reasonErrorId : null, error ? decisionErrorId : null]
      .filter(Boolean)
      .join(" ") || undefined;

  return (
    <section
      className={`approval-slip${inQueue ? " approval-slip--queue" : ""}`}
      aria-label="Refund waiting for staff approval"
      aria-busy={busy ? "true" : undefined}
    >
      <div className="approval-head">
        <div>
          <h3 className="approval-title">Refund needs staff approval</h3>
          {threadId ? (
            <p className="approval-thread">
              Thread <code className="mono">{threadId}</code>
            </p>
          ) : null}
        </div>
        <p className="approval-amount">{formatPkr(approval.amount)}</p>
      </div>
      <dl className="approval-details">
        <div>
          <dt>Order</dt>
          <dd className="mono">{approval.order_id || "Not set"}</dd>
        </div>
        <div>
          <dt>Item</dt>
          <dd className="mono">{approval.sku || "Not set"}</dd>
        </div>
        <div>
          <dt>Reason</dt>
          <dd>{approval.reason || "Not set"}</dd>
        </div>
      </dl>
      <div className="field">
        <label className="field-label" htmlFor={inputId}>
          Staff reason (required)
        </label>
        <textarea
          id={inputId}
          name="staff-reason"
          className="field-input"
          rows={2}
          value={reason}
          onChange={(event) => onReasonChange(event.target.value)}
          autoComplete="off"
          placeholder="For example: a photo confirmed package damage…"
          aria-invalid={reasonError ? "true" : undefined}
          aria-describedby={describedBy}
          disabled={busy}
        />
        {reasonError ? (
          <p className="field-error" id={reasonErrorId}>
            {reasonError}
          </p>
        ) : null}
      </div>
      {error ? (
        <p className="field-error" id={decisionErrorId} role="alert">
          {error}
        </p>
      ) : null}
      <div className="approval-actions">
        <button
          type="button"
          className="btn btn--primary"
          onClick={() => onDecide("approve")}
          disabled={busy}
        >
          {busy && busyChoice === "approve" ? (
            <span className="spinner" aria-hidden="true"></span>
          ) : null}
          {busy && busyChoice === "approve"
            ? "Approving refund…"
            : "Approve refund"}
        </button>
        <button
          type="button"
          className="btn btn--reject"
          onClick={() => onDecide("reject")}
          disabled={busy}
        >
          {busy && busyChoice === "reject" ? (
            <span className="spinner" aria-hidden="true"></span>
          ) : null}
          {busy && busyChoice === "reject"
            ? "Rejecting refund…"
            : "Reject refund"}
        </button>
      </div>
    </section>
  );
}
