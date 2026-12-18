import ApprovalSlip from "./ApprovalSlip.jsx";
import RecordsTabs from "./RecordsTabs.jsx";

export default function StaffDesk({
  desk,
  onRefresh,
  reasonDrafts,
  onReasonChange,
  reasonErrors,
  decisionStates,
  onDecide,
  notice,
}) {
  const anyLoading = ["approvals", "refunds", "tickets", "summary"].some(
    (key) => desk[key].status === "loading",
  );
  const approvals = desk.approvals.items;

  return (
    <div className="panel desk-panel" aria-labelledby="desk-heading">
      <header className="desk-header">
        <div>
          <h2 id="desk-heading" className="panel-title">
            Staff desk
          </h2>
          <p className="desk-subtitle">
            Waiting refunds, paid refunds, tickets and log counts.
          </p>
        </div>
        <button
          type="button"
          className="btn btn--secondary btn--compact"
          onClick={onRefresh}
          disabled={anyLoading}
          aria-busy={anyLoading ? "true" : undefined}
        >
          {anyLoading ? (
            <span className="spinner spinner--dark" aria-hidden="true"></span>
          ) : null}
          {anyLoading ? "Refreshing..." : "Refresh desk"}
        </button>
      </header>

      <p className="desk-notice" role="status">
        {notice}
      </p>

      <section className="desk-section" aria-labelledby="waiting-heading">
        <div className="section-head">
          <h3 id="waiting-heading">Waiting for approval</h3>
          <span className="section-count mono">{approvals.length} waiting</span>
        </div>

        {desk.approvals.error ? (
          <div className="inline-error" role="alert">
            <span>{desk.approvals.error}</span>
            <button
              type="button"
              className="btn btn--secondary btn--compact"
              onClick={onRefresh}
              disabled={anyLoading}
            >
              Retry desk
            </button>
          </div>
        ) : null}

        {desk.approvals.status === "loading" && approvals.length === 0 ? (
          <p className="loading-line" role="status">
            <span className="spinner spinner--dark" aria-hidden="true"></span>
            Loading waiting approvals...
          </p>
        ) : null}

        {desk.approvals.status !== "loading" &&
        !desk.approvals.error &&
        approvals.length === 0 ? (
          <p className="empty-note">
            No refunds are waiting. When the copilot requests one, it lands here
            for a staff decision.
          </p>
        ) : null}

        {approvals.length > 0 ? (
          <div className="queue-list">
            {approvals.map((item, index) => {
              const threadKey = item.thread_id || "";
              const state = decisionStates[threadKey] || {};
              return (
                <ApprovalSlip
                  key={`${threadKey}-${item.order_id}-${item.sku}-${index}`}
                  approval={item}
                  threadId={threadKey}
                  reason={reasonDrafts[threadKey] ?? ""}
                  onReasonChange={(value) => onReasonChange(threadKey, value)}
                  reasonError={reasonErrors[threadKey]}
                  onDecide={(decision) => onDecide(threadKey, decision)}
                  busy={Boolean(state.busy)}
                  busyChoice={state.choice}
                  error={state.error}
                  idPrefix={`queue-${threadKey}-${index}`}
                  inQueue
                />
              );
            })}
          </div>
        ) : null}
      </section>

      <RecordsTabs desk={desk} onRefresh={onRefresh} />
    </div>
  );
}
