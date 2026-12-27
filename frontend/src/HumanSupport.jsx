import { useState } from "react";
import { Headphones, Send } from "lucide-react";

import {
  takeOverConversation,
  sendOperatorReply,
} from "./api";

export default function HumanSupport({
  details,
  apiKey,
  onRefresh,
}) {
  const [reply, setReply] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const eligible = [
    "started",
    "collecting_details",
    "awaiting_confirmation",
    "escalated",
  ].includes(details.state);

  const escalated = details.state === "escalated";

  async function handleTakeover() {
    setBusy(true);
    setError("");
    setNotice("");

    try {
      await takeOverConversation(
        details.conversation_id,
        apiKey
      );

      setNotice("Human takeover successful.");

      await onRefresh();
    } catch {
      setError("Unable to take over conversation.");
    } finally {
      setBusy(false);
    }
  }

  async function handleReply(event) {
    event.preventDefault();

    if (!reply.trim() || busy) return;

    setBusy(true);
    setError("");
    setNotice("");

    try {
      await sendOperatorReply(
        details.conversation_id,
        reply.trim(),
        apiKey
      );

      setReply("");
      setNotice("Operator reply recorded.");

      await onRefresh();
    } catch (err) {
      const message = err.response?.data?.detail;

      setError(
        typeof message === "string"
          ? message
          : "Unable to send operator reply."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="human-support">
      <h3>
        <Headphones size={20} />
        Human Support
      </h3>

      {!eligible && (
        <p>This conversation is not eligible for takeover.</p>
      )}

      {eligible && !escalated && (
        <button
          className="primary-button"
          onClick={handleTakeover}
          disabled={busy}
        >
          <Headphones size={16} />
          {busy ? "Please wait..." : "Take Over Conversation"}
        </button>
      )}

      {escalated && (
        <>
          <p className="human-active">
            Human assistance mode
          </p>

          <form onSubmit={handleReply}>
            <textarea
              placeholder="Type your operator reply..."
              value={reply}
              onChange={(e) => setReply(e.target.value)}
              maxLength={1500}
              rows={4}
              disabled={busy}
              required
            />

            <button
              className="primary-button"
              disabled={busy || !reply.trim()}
            >
              <Send size={16} />
              {busy ? "Sending..." : "Send Operator Reply"}
            </button>
          </form>
        </>
      )}

      {error && (
        <p className="error-message">{error}</p>
      )}

      {notice && (
        <p className="human-active">{notice}</p>
      )}
    </section>
  );
}
