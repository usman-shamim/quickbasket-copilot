import { useRef, useState } from "react";
import { formatPkr } from "../format.js";

const TABS = [
  { id: "refunds", label: "Refunds" },
  { id: "tickets", label: "Tickets" },
  { id: "summary", label: "Log summary" },
];

const SUMMARY_ROWS = [
  ["messages_in", "Messages in"],
  ["messages_out", "Messages out"],
  ["tool_calls", "Tool calls"],
  ["tool_errors", "Tool errors"],
  ["blocked", "Blocked messages"],
  ["refunds_approved", "Refunds approved"],
  ["refunds_rejected", "Refunds rejected"],
  ["errors", "Errors"],
];

function RetryError({ message, onRefresh }) {
  return (
    <div className="inline-error" role="alert">
      <span>{message}</span>
      <button
        type="button"
        className="btn btn--secondary btn--compact"
        onClick={onRefresh}
      >
        Retry desk
      </button>
    </div>
  );
}

function LoadingLine({ label }) {
  return (
    <p className="loading-line" role="status">
      <span className="spinner spinner--dark" aria-hidden="true"></span>
      {label}
    </p>
  );
}

function RefundsTable({ items }) {
  return (
    <div
      className="table-wrap"
      role="region"
      aria-label="Paid refunds table"
      tabIndex={0}
    >
      <table className="records-table">
        <caption className="visually-hidden">Paid refunds</caption>
        <thead>
          <tr>
            <th scope="col">Refund</th>
            <th scope="col">Order</th>
            <th scope="col">Item</th>
            <th scope="col">Reason</th>
            <th scope="col">Amount</th>
          </tr>
        </thead>
        <tbody>
          {items.map((refund) => (
            <tr key={refund.refund_id}>
              <td className="cell-mono">{refund.refund_id}</td>
              <td className="cell-mono">{refund.order_id}</td>
              <td className="cell-mono">{refund.sku}</td>
              <td>{refund.reason}</td>
              <td className="cell-mono cell-amount">
                {formatPkr(refund.amount)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TicketsTable({ items }) {
  return (
    <div
      className="table-wrap"
      role="region"
      aria-label="Tickets table"
      tabIndex={0}
    >
      <table className="records-table">
        <caption className="visually-hidden">Support tickets</caption>
        <thead>
          <tr>
            <th scope="col">Ticket</th>
            <th scope="col">Category</th>
            <th scope="col">Priority</th>
            <th scope="col">Summary</th>
            <th scope="col">Order</th>
          </tr>
        </thead>
        <tbody>
          {items.map((ticket) => (
            <tr key={ticket.ticket_id}>
              <td className="cell-mono">{ticket.ticket_id}</td>
              <td>{ticket.category}</td>
              <td>{ticket.priority}</td>
              <td>{ticket.summary}</td>
              <td className="cell-mono">{ticket.order_id || "Not linked"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function RecordsTabs({ desk, onRefresh }) {
  const [activeTab, setActiveTab] = useState("refunds");
  const tabRefs = useRef({});

  function handleTabKeyDown(event) {
    const ids = TABS.map((tab) => tab.id);
    const index = ids.indexOf(activeTab);
    let nextId = null;
    if (event.key === "ArrowRight") {
      nextId = ids[(index + 1) % ids.length];
    } else if (event.key === "ArrowLeft") {
      nextId = ids[(index - 1 + ids.length) % ids.length];
    } else if (event.key === "Home") {
      nextId = ids[0];
    } else if (event.key === "End") {
      nextId = ids[ids.length - 1];
    }
    if (nextId === null) {
      return;
    }
    event.preventDefault();
    setActiveTab(nextId);
    requestAnimationFrame(() => {
      const node = tabRefs.current[nextId];
      if (node) {
        node.focus();
      }
    });
  }

  function renderTabPanel(tabId) {
    if (tabId === "refunds") {
      const part = desk.refunds;
      return (
        <>
          {part.error ? (
            <RetryError message={part.error} onRefresh={onRefresh} />
          ) : null}
          {part.status === "loading" && part.items.length === 0 ? (
            <LoadingLine label="Loading paid refunds..." />
          ) : null}
          {part.status !== "loading" &&
          !part.error &&
          part.items.length === 0 ? (
            <p className="empty-note">
              No refunds have been paid yet. Approved refunds appear here with
              the order, item and amount.
            </p>
          ) : null}
          {part.items.length > 0 ? <RefundsTable items={part.items} /> : null}
        </>
      );
    }
    if (tabId === "tickets") {
      const part = desk.tickets;
      return (
        <>
          {part.error ? (
            <RetryError message={part.error} onRefresh={onRefresh} />
          ) : null}
          {part.status === "loading" && part.items.length === 0 ? (
            <LoadingLine label="Loading tickets..." />
          ) : null}
          {part.status !== "loading" &&
          !part.error &&
          part.items.length === 0 ? (
            <p className="empty-note">
              No tickets have been created yet. Complaints and follow-ups from
              the copilot appear here.
            </p>
          ) : null}
          {part.items.length > 0 ? <TicketsTable items={part.items} /> : null}
        </>
      );
    }

    const part = desk.summary;
    const data = part.data || {};
    const isZero = SUMMARY_ROWS.every(
      ([key]) => Number(data[key] || 0) === 0,
    );
    return (
      <>
        {part.error ? (
          <RetryError message={part.error} onRefresh={onRefresh} />
        ) : null}
        {part.status === "loading" && !part.data ? (
          <LoadingLine label="Loading log summary..." />
        ) : null}
        {part.data ? (
          <>
            {isZero ? (
              <p className="empty-note">
                No log entries yet. Chat and tool activity will be counted
                here.
              </p>
            ) : (
              <p className="summary-note">Counts from the copilot log.</p>
            )}
            <dl className="summary-list">
              {SUMMARY_ROWS.map(([key, label]) => (
                <div className="summary-row" key={key}>
                  <dt>{label}</dt>
                  <dd>
                    {Number(data[key] || 0).toLocaleString("en-US")}
                  </dd>
                </div>
              ))}
            </dl>
          </>
        ) : null}
      </>
    );
  }

  const counts = {
    refunds: desk.refunds.items.length,
    tickets: desk.tickets.items.length,
  };

  return (
    <div className="records">
      <div className="tabs" role="tablist" aria-label="What has happened so far">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            ref={(node) => {
              tabRefs.current[tab.id] = node;
            }}
            type="button"
            role="tab"
            id={`tab-${tab.id}`}
            aria-selected={activeTab === tab.id}
            aria-controls={`panel-${tab.id}`}
            tabIndex={activeTab === tab.id ? 0 : -1}
            className="tab"
            onClick={() => setActiveTab(tab.id)}
            onKeyDown={handleTabKeyDown}
          >
            {tab.label}
            {tab.id !== "summary" ? (
              <span className="tab-count mono">{counts[tab.id]}</span>
            ) : null}
          </button>
        ))}
      </div>
      {TABS.map((tab) => (
        <div
          key={tab.id}
          id={`panel-${tab.id}`}
          role="tabpanel"
          aria-labelledby={`tab-${tab.id}`}
          className="tab-panel"
          tabIndex={0}
          hidden={activeTab !== tab.id}
        >
          {renderTabPanel(tab.id)}
        </div>
      ))}
    </div>
  );
}
