import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Modal from "../../components/Modal.jsx";
import { useApp } from "../../context/AppContext.jsx";
import { useNow } from "../../hooks/useNow.js";
import { combinationQuantity } from "../../utils/calc.js";
import { dateTime, elapsed, etb } from "../../utils/format.js";
import { displayName } from "../../utils/displayName.js";

export default function OrderCard({ order }) {
  const { user, submit, pending } = useApp();
  const navigate = useNavigate();
  const now = useNow();
  const [deleting, setDeleting] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [showAllCombinations, setShowAllCombinations] = useState(false);

  const deleted = !!order.deleted_at;
  const expired = user.role !== "admin" && now >= Date.parse(order.editable_until);
  const allowed = order.can_edit && !expired && !deleted;
  const why = !allowed && !deleted
    ? order.permission_message || "The 30-minute window has ended. Ask the administrator to change this order."
    : null;
  const waiting = pending.some((op) => op.orderId === order.id && op.status !== "failed");
  const timer = elapsed((deleted ? Date.parse(order.deleted_at) : now) - Date.parse(order.created_at));
  const hasHiddenCombinations = order.combinations.length > 3 && !showAllCombinations;
  const visibleCombinations = hasHiddenCombinations ? order.combinations.slice(0, 2) : order.combinations;
  const hiddenCount = order.combinations.length - visibleCombinations.length;

  const act = async (type, details) => {
    setBusy(true);
    await submit(type, { orderId: order.id, label: order.label, ...details });
    setBusy(false);
  };

  return (
    <article className={`order ${order.status} ${deleted ? "deleted" : ""}`} data-testid={`order-${order.number}`}>
      <header className="order-head">
        <Link to={`/orders/${order.id}`} className="order-number-badge"
              aria-label={`Order ${order.number}`}>{order.number}</Link>
        <div className="order-actions">
          {!deleted && order.can_approve && (
            <button className="btn approve" disabled={busy || waiting}
                    onClick={() => act("approve", { version: order.version })}>✓ Approve</button>
          )}
          {!deleted && order.status === "approved" && (
            <span className="badge approved">✓ Approved</span>
          )}
          {!deleted && (
            <>
              <button className="btn edit-order" disabled={!allowed || busy || waiting}
                      onClick={() => navigate(`/orders/${order.id}/edit`)}>✎ Edit</button>
              <button className="btn delete-order" disabled={!allowed || busy || waiting}
                      onClick={() => setDeleting(true)}>▤ Delete</button>
            </>
          )}
          {deleted && <span className="badge void">Deleted</span>}
        </div>
      </header>

      <div className="order-combinations">
        <div className="combination-counts" aria-label="Food quantities per combination">
          {visibleCombinations.map((c) => (
            <span className="combination-count" key={c.number}
                  aria-label={`${combinationQuantity(c.items)} foods in combination ${c.number}`}>
              {combinationQuantity(c.items)}
            </span>
          ))}
        </div>
        {visibleCombinations.map((c) => (
          <p className="combo-items" key={c.number}>
            <span className="combo-bullet" aria-hidden="true">●</span>
            <span>{c.items.map((i, index) => (
              <span className="combo-item" key={`${c.number}-${i.name}-${index}`}>
                <span className="combo-item-name">{i.name}</span>{" "}
                <strong className="combo-item-quantity">{i.quantity}</strong>
              </span>
            )).reduce((parts, item, index) => index ? [...parts, " + ", item] : [item], [])}</span>
          </p>
        ))}
      </div>
      {order.combinations.length > 3 && (
        <button type="button" className="expand-combinations"
                aria-expanded={!hasHiddenCombinations}
                onClick={() => setShowAllCombinations((value) => !value)}>
          {hasHiddenCombinations ? `Show ${hiddenCount} more combinations` : "Show fewer combinations"}
        </button>
      )}

      <footer className="order-footer">
        <div className="order-footer-total">
          <strong className="order-total-price">{etb(order.total)}</strong>
        </div>
        <span className="timer-pill" title={`Created at ${dateTime(order.created_at)}`}>◷ {timer}</span>
        <span className="order-creator" title={`Created at ${dateTime(order.created_at)}`}>
          <span aria-hidden="true">♙</span> Sent by: <strong>{displayName(order.creator)}</strong>
        </span>
        {order.approvals.map((a) => (
          <p className="meta approval" key={a.username}>Approved by: <strong>{displayName(a.username)}</strong> · Approved at: {dateTime(a.approved_at)}</p>
        ))}
        {deleted && (
          <p className="meta">Deleted by: <strong>{displayName(order.deleted_by)}</strong> · {dateTime(order.deleted_at)}
            {order.delete_reason ? ` · Reason: ${order.delete_reason}` : ""}</p>
        )}
        {waiting && <p className="notice">A change to this order is waiting to be sent.</p>}

        {why && <p className="why">{why}</p>}
      </footer>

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
