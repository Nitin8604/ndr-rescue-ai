import { useState } from "react";

import App from "./App";
import Dashboard from "./Dashboard";

import "./Dashboard.css";

export default function Root() {
  const [page, setPage] = useState("chat");

  return (
    <>
      <nav className="app-navigation">
        <button
          className={page === "chat" ? "selected" : ""}
          onClick={() => setPage("chat")}
        >
          Customer Chat
        </button>

        <button
          className={page === "dashboard" ? "selected" : ""}
          onClick={() => setPage("dashboard")}
        >
          Operations Dashboard
        </button>
      </nav>

      <div hidden={page !== "chat"}>
        <App />
      </div>

      <div hidden={page !== "dashboard"}>
        <Dashboard />
      </div>
    </>
  );
}
