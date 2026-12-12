import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Modal from "../../components/Modal.jsx";
import { useApp } from "../../context/AppContext.jsx";
import { useNow } from "../../hooks/useNow.js";
import { dateTime, elapsed, etb } from "../../utils/format.js";

export default function OrderCard({ order }) {
  const { user, submit, pending } = useApp();
  const navigate = useNavigate();
  const now = useNow();
  const [deleting, setDeleting] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);

  const deleted = !!order.deleted_at;
  const expired = user.role !== "admin" && now >= Date.parse(order.editable_until);
  const allowed = order.can_edit && !expired && !deleted;
  const why = !allowed && !deleted
    ? order.permission_message || "The 30-minute window has ended. Ask the administrator to change this order."
    : null;
  const waiting = pending.some((op) => op.orderId === order.id && op.status !== "failed");
  const timer = elapsed((deleted ? Date.parse(order.deleted_at) : now) - Date.parse(order.created_at));

  const act = async (type, details) => {
    setBusy(true);
    await submit(type, { orderId: order.id, label: order.label, ...details });
    setBusy(false);
  };

  return (
    <article className={`order ${order.status} ${deleted ? "deleted" : ""}`} data-testid={`order-${order.number}`}>
      <header className="order-head">
        <Link to={`/orders/${order.id}`} className="order-label">{order.label}</Link>
        <span className={`badge ${deleted ? "void" : order.status}`}>
          {deleted ? "✕ Deleted" : order.status === "approved" ? "✓ Approved" : "◷ Pending"}
        </span>
        <span className="timer" title="Time since the order was created">⏱ {timer}</span>
      </header>

      {order.combinations.map((c) => (
        <div className="order-combo" key={c.number}>
          <p className="combo-text">● {c.items.map((i) => `${i.quantity} ${i.name}`).join(" + ")}</p>
          <ul>
            {c.items.map((i) => (
              <li className="split" key={i.food_id}>
                <span>{i.quantity} × {i.name} @ {etb(i.unit_price)}</span><span>{etb(i.subtotal)}</span>
              </li>
            ))}
          </ul>
          <div className="split subtotal"><span>Subtotal</span><span>{etb(c.subtotal)}</span></div>
        </div>
      ))}

      <div className="total-bar"><span>Total</span><strong>{etb(order.total)}</strong></div>
      <p className="meta">Created by: <strong>{order.creator}</strong> · {dateTime(order.created_at)}</p>
      {order.approvals.map((a) => (
        <p className="meta approval" key={a.username}>Approved by: <strong>{a.username}</strong> · Approved at: {dateTime(a.approved_at)}</p>
      ))}
      {deleted && (
        <p className="meta">Deleted by: <strong>{order.deleted_by}</strong> · {dateTime(order.deleted_at)}
          {order.delete_reason ? ` · Reason: ${order.delete_reason}` : ""}</p>
      )}
      {waiting && <p className="notice">A change to this order is waiting to be sent.</p>}

      {!deleted && (
        <div className="row">
          {order.can_approve && (
            <button className="btn green" disabled={busy || waiting}
                    onClick={() => act("approve", { version: order.version })}>✓ Approve</button>
          )}
          <button className="btn primary" disabled={!allowed || busy || waiting}
                  onClick={() => navigate(`/orders/${order.id}/edit`)}>Edit</button>
          <button className="btn danger" disabled={!allowed || busy || waiting}
                  onClick={() => setDeleting(true)}>Delete</button>
        </div>
      )}
      {why && <p className="why">{why}</p>}

      {deleting && (
        <Modal title={`Delete ${order.label}?`} onClose={() => setDeleting(false)}
               footer={<>
                 <button className="btn ghost" onClick={() => setDeleting(false)}>Keep order</button>
                 <button className="btn danger grow" onClick={() => {
                   setDeleting(false);
                   act("delete", { payload: { version: order.version, reason: reason.trim() || null } });
                 }}>Delete order</button>
               </>}>
          <p>This removes {order.label} ({etb(order.total)}) from active orders. It stays in the audit history and its number is never used again.</p>
          <label>Reason (optional)<input value={reason} maxLength={300} onChange={(e) => setReason(e.target.value)} /></label>
        </Modal>
      )}
    </article>
  );
}
