import { useEffect, useRef, useState } from "react";
import {
  Bot,
  Send,
  Package,
  ShieldCheck,
  Truck,
  RefreshCw,
  MessageCircle,
  LoaderCircle,
  MapPin,
  Headphones,
} from "lucide-react";

import {
  checkHealth,
  startConversation,
  sendMessage,
  getCustomerUpdates,
} from "./api";

import "./App.css";

const quickReplies = [
  "Tomorrow morning",
  "Kal subah delivery karo",
  "YES",
  "NO",
  "I need human help",
  "STOP",
];

function App() {
  const [awb, setAwb] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [conversationId, setConversationId] = useState("");
  const [messages, setMessages] = useState([]);
  const [customerToken, setCustomerToken] = useState("");
  const [chatState, setChatState] = useState("");
  const seenMessages = useRef(new Set());
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [online, setOnline] = useState(false);
  const [error, setError] = useState("");
  const [showAddress, setShowAddress] = useState(false);

  const [address, setAddress] = useState({
    line1: "",
    landmark: "",
    city: "",
    pincode: "",
  });

  const bottomRef = useRef(null);

  useEffect(() => {
    checkHealth()
      .then((data) => setOnline(data.status === "healthy"))
      .catch(() => setOnline(false));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  useEffect(() => {
    if (!conversationId || !customerToken || loading) return;
    if (chatState === "opted_out") return;

    let active = true;
    let busy = false;

    async function poll() {
      if (busy || !active) return;
      busy = true;

      try {
        const data = await getCustomerUpdates(
          conversationId,
          customerToken
        );

        if (!active) return;

        setChatState(data.state);

        if (data.state === "opted_out") {
          setShowAddress(false);
          return;
        }

        if (data.human_takeover) {
          setShowAddress(false);
        }

        const incoming = (data.messages || [])
          .filter((item) => {
            if (seenMessages.current.has(item.id)) return false;
            seenMessages.current.add(item.id);
            return true;
          })
          .map((item) => ({
            id: item.id,
            role: item.role,
            text: item.text,
            time: new Date(item.created_at).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            }),
          }));

        if (incoming.length) {
          setMessages((previous) => [...previous, ...incoming]);
        }
      } catch (err) {
        if (active && err.response?.status === 404) {
          setError("Session expired. Start a new conversation.");
          setCustomerToken("");
        }
      } finally {
        busy = false;
      }
    }

    poll();

    const timer = setInterval(poll, 5000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [conversationId, customerToken, loading, chatState]);

  function formatMessages(items, role = "assistant") {
    return (items || []).map((item) => ({
      id: crypto.randomUUID(),
      role,
      text: item.text,
      time: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    }));
  }

  async function handleStart(event) {
    event.preventDefault();

    if (!awb.trim() || !apiKey.trim() || loading) return;

    setLoading(true);
    setError("");

    try {
      const data = await startConversation(awb, apiKey);

      setConversationId(data.conversation_id);
      seenMessages.current.clear();
      setCustomerToken(data.customer_token || "");
      setChatState("started");
      setMessages([]);
      setApiKey("");
      setShowAddress(false);
    } catch {
      setError(
        "Unable to start conversation. Check AWB, API key and backend."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleSend(text = input, privateAddress = false) {
    if (!text.trim() || !conversationId || loading) return;
    if (chatState === "opted_out") return;

    setLoading(true);
    setError("");
    setInput("");

    setMessages((previous) => [
      ...previous,
      ...formatMessages(
        [{
          text: privateAddress
            ? "Corrected address submitted securely."
            : text,
        }],
        "customer"
      ),
    ]);

    try {
      const data = await sendMessage(conversationId, text);

      // Server messages are displayed through polling.
      // Avoid displaying the same response twice.
      if (!customerToken) {
        setMessages((previous) => [
          ...previous,
          ...formatMessages(data.messages),
        ]);
      }

      const reply = (data.messages || [])
        .map((item) => item.text)
        .join(" ")
        .toLowerCase();

      if (reply.includes("secure address form")) {
        setShowAddress(true);
      }
    } catch {
      setError(
        "Message result could not be confirmed. Do not repeatedly submit confirmation."
      );
    } finally {
      setLoading(false);
    }
  }

  function handleAddress(event) {
    event.preventDefault();

    const text = Object.entries(address)
      .map(([key, value]) => `${key}: ${value}`)
      .join("; ");

    setShowAddress(false);

    handleSend(text, true);

    setAddress({
      line1: "",
      landmark: "",
      city: "",
      pincode: "",
    });
  }

  function resetChat() {
    setConversationId("");
    setCustomerToken("");
    setChatState("");
    seenMessages.current.clear();
    setMessages([]);
    setInput("");
    setError("");
    setAwb("");
    setApiKey("");
    setShowAddress(false);
    setAddress({
      line1: "",
      landmark: "",
      city: "",
      pincode: "",
    });
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Truck size={26} />
          </div>
          <div>
            <h1>NDR Rescue AI</h1>
            <p>Intelligent delivery recovery</p>
          </div>
        </div>

        <div className={`status ${online ? "online" : "offline"}`}>
          <span className="status-dot" />
          {online ? "Backend online" : "Backend unavailable"}
        </div>
      </header>

      <main className="workspace">
        <aside className="sidebar">
          <h2>Delivery workspace</h2>
          <p className="muted">
            Connect a failed shipment to the AI assistant.
          </p>

          <form onSubmit={handleStart} className="connect-form">
            <label>Shipment AWB</label>
            <input
              value={awb}
              onChange={(e) => setAwb(e.target.value)}
              placeholder="Enter shipment AWB"
              required
              disabled={!!conversationId || loading}
            />

            <label>TMS sandbox API key</label>
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="Enter your sandbox key"
              autoComplete="off"
              required
              disabled={!!conversationId || loading}
            />

            <button
              className="primary-button"
              disabled={loading || !!conversationId}
            >
              <MessageCircle size={18} />
              Start conversation
            </button>
          </form>

          <button
            className="secondary-button"
            onClick={resetChat}
            disabled={loading}
          >
            <RefreshCw size={16} />
            New conversation
          </button>

          <div className="info-card">
            <ShieldCheck size={23} />
            <div>
              <strong>Confirmation-first workflow</strong>
              <p>Delivery changes require customer confirmation.</p>
            </div>
          </div>

          <div className="info-card">
            <Bot size={23} />
            <div>
              <strong>Multilingual assistant</strong>
              <p>English, Hindi, Hinglish and Tamil.</p>
            </div>
          </div>

          <div className="info-card">
            <Headphones size={23} />
            <div>
              <strong>Human escalation</strong>
              <p>Customers can request human assistance.</p>
            </div>
          </div>
        </aside>

        <section className="chat-panel">
          <div className="chat-header">
            <div className="avatar">
              <Bot size={28} />
            </div>
            <div>
              <h3>Dellivery AI Assistant</h3>
              <p>{conversationId ? `AWB: ${awb}` : "Delivery support"}</p>
            </div>
          </div>

          <div className="messages">
            {!conversationId && (
              <div className="empty-state">
                <Package size={56} />
                <h2>Recover a failed delivery</h2>
                <p>
                  Enter your AWB and sandbox API key
                  to start a conversation.
                </p>
              </div>
            )}

            {conversationId && (
              <div className="chat-notice">
                Sandbox delivery recovery conversation
              </div>
            )}

            {messages.map((message) => (
              <div
                key={message.id}
                className={`message-row ${message.role}`}
              >
                <div className="bubble">
                  {message.role === "operator" && (
                    <strong className="operator-label">
                      Human Support
                    </strong>
                  )}
                  <div>{message.text}</div>
                  <small>{message.time}</small>
                </div>
              </div>
            ))}

            {loading && (
              <div className="typing">
                <LoaderCircle className="spin" size={17} />
                Processing request...
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {error && (
            <div className="error-message" role="alert">
              {error}
            </div>
          )}

          {showAddress && conversationId && (
            <form className="address-form" onSubmit={handleAddress}>
              <h3>Correct delivery address</h3>

              {Object.keys(address).map((field) => (
                <input
                  key={field}
                  placeholder={field}
                  value={address[field]}
                  onChange={(e) =>
                    setAddress((previous) => ({
                      ...previous,
                      [field]: e.target.value,
                    }))
                  }
                  pattern={field === "pincode" ? "[1-9][0-9]{5}" : undefined}
                  required
                />
              ))}

              <button className="primary-button" disabled={loading}>
                Submit address for validation
              </button>
            </form>
          )}

          <div className="quick-replies">
            {quickReplies.map((reply) => (
              <button
                key={reply}
                disabled={!conversationId || loading || chatState === "opted_out"}
                onClick={() => handleSend(reply)}
              >
                {reply}
              </button>
            ))}
          </div>

          <form
            className="composer"
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
          >
            <button
              type="button"
              className="address-button"
              title="Correct address"
              disabled={!conversationId || loading || chatState === "opted_out"}
              onClick={() =>
                handleSend("I want to change my address")
              }
            >
              <MapPin size={22} />
            </button>

            <input
              placeholder="Type your message..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={!conversationId || loading || chatState === "opted_out"}
            />

            <button
              className="send-button"
              disabled={!conversationId || !input.trim() || loading || chatState === "opted_out"}
              aria-label="Send message"
            >
              <Send size={21} />
            </button>
          </form>
        </section>
      </main>

      <footer>
        NDR Rescue AI | AI-powered failed delivery resolution
      </footer>
    </div>
  );
}

export default App;
