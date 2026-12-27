import HumanSupport from "./HumanSupport";
import { useState, useEffect } from "react";
import {
  Users,
  CheckCircle,
  TrendingUp,
  Clock,
  Package,
  Headphones,
  RefreshCw,
  Search,
  X,
} from "lucide-react";

import {
  getDashboard,
  getConversationDetails,
} from "./api";

import "./Dashboard.css";

export default function Dashboard() {
  const [apiKey, setApiKey] = useState("");
  const [connected, setConnected] = useState(false);
  const [data, setData] = useState(null);
  const [details, setDetails] = useState(null);
  const [search, setSearch] = useState("");
  const [reason, setReason] = useState("all");
  const [status, setStatus] = useState("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function loadDashboard() {
    if (!apiKey.trim()) return;

    setLoading(true);
    setError("");

    try {
      const result = await getDashboard(apiKey);
      setData(result);
      setConnected(true);
    } catch {
      setError("Unable to load dashboard. Check your sandbox key.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!connected || !apiKey) return;

    let active = true;
    let busy = false;

    const timer = setInterval(async () => {
      if (busy) return;
      busy = true;

      try {
        const result = await getDashboard(apiKey);

        if (active) {
          setData(result);
          setError("");
        }
      } catch {
        if (active) {
          setError("Automatic refresh failed. Retry manually.");
        }
      } finally {
        busy = false;
      }
    }, 15000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [connected, apiKey]);

  async function openDetails(id) {
    setError("");

    try {
      const result = await getConversationDetails(id, apiKey);
      setDetails(result);
    } catch {
      setError("Unable to load conversation details.");
    }
  }

  function disconnect() {
    setConnected(false);
    setApiKey("");
    setData(null);
    setDetails(null);
    setError("");
  }

  const metrics = data?.metrics || {};

  const cards = [
    {
      label: "Total conversations",
      value: metrics.total ?? 0,
      icon: Package,
    },
    {
      label: "Customers contacted",
      value: metrics.contacted ?? 0,
      icon: Users,
    },
    {
      label: "Resolved cases",
      value: metrics.resolved ?? 0,
      icon: CheckCircle,
    },
    {
      label: "Rescued cases",
      value: metrics.rescued ?? 0,
      icon: TrendingUp,
    },
    {
      label: "Rescue rate",
      value: `${metrics.rescue_rate ?? 0}%`,
      icon: TrendingUp,
    },
    {
      label: "Median resolution",
      value: metrics.median_resolution_minutes == null
        ? "N/A"
        : `${metrics.median_resolution_minutes} min`,
      icon: Clock,
    },
    {
      label: "Human escalation",
      value: metrics.escalated ?? 0,
      icon: Headphones,
    },
  ];

  const conversations = data?.conversations || [];

  const filtered = conversations.filter((item) => {
    const matchesSearch =
      `${item.awb} ${item.brand || ""}`
        .toLowerCase()
        .includes(search.toLowerCase());

    const matchesReason =
      reason === "all" || item.reason === reason;

    const matchesStatus =
      status === "all" || item.status === status;

    return matchesSearch && matchesReason && matchesStatus;
  });

  const reasons = [
    ...new Set(conversations.map((item) => item.reason)),
  ];

  const statuses = [
    ...new Set(conversations.map((item) => item.status)),
  ];

  return (
    <div className="ops-container">
      <div className="ops-heading">
        <div>
          <h1>NDR Operations Console</h1>
          <p>Monitor delivery recovery conversations</p>
        </div>

        {connected && (
          <span className="ops-live">
            Live refresh every 15 seconds
          </span>
        )}
      </div>

      <form
        className="ops-connect"
        onSubmit={(e) => {
          e.preventDefault();
          loadDashboard();
        }}
      >
        <input
          type="password"
          placeholder="Enter TMS sandbox API key"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          disabled={connected}
          required
          autoComplete="off"
        />

        <button
          className="primary-button"
          disabled={loading}
        >
          <RefreshCw size={16} />
          {loading
            ? "Loading..."
            : connected
              ? "Refresh"
              : "Connect dashboard"}
        </button>

        {connected && (
          <button
            type="button"
            className="primary-button"
            onClick={disconnect}
            disabled={loading}
          >
            Disconnect
          </button>
        )}
      </form>

      {error && (
        <div className="error-message">{error}</div>
      )}

      {!data && (
        <div className="ops-empty">
          Connect your sandbox tenant to view live metrics.
        </div>
      )}

      {data && (
        <>
          <div className="metric-grid">
            {cards.map(({ label, value, icon: Icon }) => (
              <div className="metric-card" key={label}>
                <div className="metric-label">
                  {label}
                  <Icon size={20} />
                </div>
                <strong>{value}</strong>
              </div>
            ))}
          </div>

          <section className="ops-table-card">
            <h2>Shipment conversations</h2>

            <div className="ops-filters">
              <div className="ops-search">
                <Search size={18} />
                <input
                  placeholder="Search AWB or brand"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>

              <select
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              >
                <option value="all">All reasons</option>
                {reasons.map((item) => (
                  <option key={item} value={item}>
                    {item.replaceAll("_", " ")}
                  </option>
                ))}
              </select>

              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="all">All statuses</option>
                {statuses.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>

            <div className="ops-table-scroll">
              <table className="ops-table">
                <thead>
                  <tr>
                    <th>AWB</th>
                    <th>Brand</th>
                    <th>NDR reason</th>
                    <th>Language</th>
                    <th>Status</th>
                    <th>Outcome</th>
                    <th>Reminders</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {filtered.map((item) => (
                    <tr key={item.conversation_id}>
                      <td>{item.awb}</td>
                      <td>{item.brand || "-"}</td>
                      <td>
                        {item.reason.replaceAll("_", " ")}
                      </td>
                      <td>{item.language}</td>
                      <td>
                        <span className={`ops-status ${item.status}`}>
                          {item.status}
                        </span>
                      </td>
                      <td>{item.outcome || "-"}</td>
                      <td>{item.reminder_count || 0}</td>
                      <td>
                        <button
                          className="view-button"
                          onClick={() =>
                            openDetails(item.conversation_id)
                          }
                        >
                          View
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {!filtered.length && (
                <p className="ops-empty">
                  No matching conversations.
                </p>
              )}
            </div>

            <p className="ops-count">
              Showing {filtered.length} of {conversations.length}
              {" "}conversations
            </p>
          </section>
        </>
      )}

      {details && (
        <div className="ops-overlay">
          <section className="ops-detail">
            <div className="ops-detail-header">
              <h2>Conversation timeline</h2>
              <button
                className="view-button"
                onClick={() => setDetails(null)}
                aria-label="Close details"
              >
                <X size={20} />
              </button>
            </div>

            <p>Status: {details.status}</p>
            <p>State: {details.state}</p>

            
            <HumanSupport
              key={details.conversation_id}
              details={details}
              apiKey={apiKey}
              onRefresh={async () => {
                await openDetails(details.conversation_id);
                await loadDashboard();
              }}
            />

            <h3>Conversation history</h3>


            {details.messages.map((message, index) => (
              <div className="timeline-item" key={index}>
                <strong>{message.role}</strong>
                <p>{message.text}</p>
                <small>
                  {new Date(message.created_at).toLocaleString()}
                </small>
              </div>
            ))}

            <h3>TMS action history</h3>

            {!details.actions.length && (
              <p>No TMS actions recorded.</p>
            )}

            {details.actions.map((action, index) => (
              <div className="timeline-item" key={index}>
                <strong>{action.type}</strong>
                <p>Status: {action.status}</p>
                <p>Attempts: {action.attempts}</p>
                <small>
                  {new Date(action.created_at).toLocaleString()}
                </small>
              </div>
            ))}
          </section>
        </div>
      )}
    </div>
  );
}
