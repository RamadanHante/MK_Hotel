import { useState } from "react";
import { api } from "../../services/api.js";
import { useApp } from "../../context/AppContext.jsx";
import Modal from "../../components/Modal.jsx";

export default function DataManagementPage() {
  const { notify, refreshOrders } = useApp();
  const [resetStep, setResetStep] = useState(0); // 0 = closed, 1 = first confirm, 2 = second confirm
  const [purgeOpen, setPurgeOpen] = useState(false);
  const [purgeKey, setPurgeKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null); // { type: "success" | "error", text: string }

  const closeReset = () => {
    if (busy) return;
    setResetStep(0);
  };

  const closePurge = () => {
    if (busy) return;
    setPurgeOpen(false);
    setPurgeKey("");
  };

  const executeReset = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const result = await api("/api/admin/orders/reset", { method: "POST" });
      setResetStep(0);
      setMessage({ type: "success", text: result.message });
      notify(result.message);
      refreshOrders();
    } catch (e) {
      setResetStep(0);
      setMessage({ type: "error", text: e.message });
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const executePurge = async (e) => {
    e.preventDefault();
    const submittedKey = purgeKey;
    setPurgeKey("");
    setBusy(true);
    setMessage(null);
    try {
      const result = await api("/api/admin/orders/purge-history", {
        method: "POST",
        body: { confirmation_key: submittedKey },
      });
      setPurgeOpen(false);
      setMessage({ type: "success", text: result.message });
      notify(result.message);
      refreshOrders();
    } catch (err) {
      setMessage({ type: "error", text: err.message });
      notify(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="narrow">
      <section className="panel">
        <h1>Data Management</h1>
        <p className="muted">
          Administrator-only tools for clearing orders and resetting order numbering.
          User accounts, sessions, menu items, categories, and settings are always preserved.
        </p>
        {message && (
          <p className={message.type === "error" ? "error" : "approval"} role="status">
            {message.text}
          </p>
        )}
      </section>

      <section className="panel">
        <h2>Delete All Orders &amp; Reset Numbering</h2>
        <p className="muted">
          Permanently deletes all current orders and resets numbering so the next order is{" "}
          <strong>AJAJA 1</strong>. Existing order audit logs and snapshots remain available on
          the Admin Activity page.
        </p>
        <div className="row">
          <button
            className="btn danger"
            disabled={busy}
            onClick={() => { setMessage(null); setResetStep(1); }}
          >
            Delete All Orders &amp; Reset Numbering
          </button>
        </div>
      </section>

      <section className="panel">
        <h2>Permanently Delete All History</h2>
        <p className="error">
          Danger: This permanently erases all orders and all order history records from the
          database and resets numbering to AJAJA 1. This action cannot be undone.
        </p>
        <div className="row">
          <button
            className="btn danger"
            disabled={busy}
            onClick={() => { setMessage(null); setPurgeKey(""); setPurgeOpen(true); }}
          >
            Permanently Delete All History
          </button>
        </div>
      </section>

      {resetStep === 1 && (
        <Modal
          title="Confirm Order Deletion (1 of 2)"
          onClose={closeReset}
          footer={
            <>
              <button className="btn ghost" disabled={busy} onClick={closeReset}>Cancel</button>
              <button
                className="btn danger grow"
                disabled={busy}
                onClick={() => setResetStep(2)}
              >
                Confirm
              </button>
            </>
          }
        >
          <p>
            All current orders, combinations, items, approvals, and related idempotency records
            will be permanently deleted, and order numbering will be reset so the next order
            receives <strong>AJAJA 1</strong>.
          </p>
          <p className="muted">
            Their audit/history records and snapshots will remain available on the Admin
            Activity/History page.
          </p>
        </Modal>
      )}

      {resetStep === 2 && (
        <Modal
          title="Final Confirmation (2 of 2)"
          onClose={closeReset}
          footer={
            <>
              <button className="btn ghost" disabled={busy} onClick={closeReset}>Cancel</button>
              <button
                className="btn danger grow"
                disabled={busy}
                onClick={executeReset}
              >
                {busy ? "Deleting…" : "Confirm"}
              </button>
            </>
          }
        >
          <p className="error">
            This will permanently delete all current orders and reset numbering to AJAJA 1.
            Are you sure you want to proceed?
          </p>
        </Modal>
      )}

      {purgeOpen && (
        <Modal
          title="Permanently Delete All History"
          onClose={closePurge}
        >
          <p className="error">
            Warning: This permanently erases all orders and all order history records from the
            database and resets numbering to AJAJA 1. This action cannot be undone.
          </p>
          <form onSubmit={executePurge}>
            <label>
              Confirmation key
              <input
                type="password"
                required
                autoComplete="off"
                disabled={busy}
                value={purgeKey}
                onChange={(e) => setPurgeKey(e.target.value)}
              />
            </label>
            <div className="row">
              <button type="button" className="btn ghost" disabled={busy} onClick={closePurge}>
                Cancel
              </button>
              <button type="submit" className="btn danger grow" disabled={busy}>
                {busy ? "Deleting…" : "Permanently Delete All History"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
