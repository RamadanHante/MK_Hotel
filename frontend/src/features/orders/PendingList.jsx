import { useApp } from "../../context/AppContext.jsx";
import { etb } from "../../utils/format.js";

const WHAT = { create: "New order", edit: "Edit", delete: "Delete", approve: "Approval" };

/** Work saved on this device that the server has NOT confirmed. */
export default function PendingList({ onRestore }) {
  const { pending, discard, foods } = useApp();
  if (!pending.length) return null;
  const names = Object.fromEntries(foods.map((f) => [f.id, f.name]));
  return (
    <div className="pending-list">
      {pending.map((op) => {
        const failed = op.status === "failed";
        return (
          <article className={`order unconfirmed ${failed ? "failed" : ""}`} key={op.key} data-testid="pending-op">
            <header className="order-head">
              <span className="order-label">{WHAT[op.type]}{op.label ? ` · ${op.label}` : ""}</span>
              <span className="badge pending">{failed ? "⚠ Not accepted" : "⇡ Pending submission"}</span>
            </header>
            {op.type === "create" && op.payload.combinations.map((c, i) => (
              <p className="combo-text" key={i}>● {c.items.map((l) => `${l.quantity} ${names[l.food_id] || "food"}`).join(" + ")}</p>
            ))}
            {op.type === "create" && op.estimate != null && <p className="meta">Estimated total: {etb(op.estimate)}</p>}
            <p className="notice">{failed ? op.error : "Not confirmed by the server yet. It will be sent automatically."}</p>
            <div className="row">
              {failed && op.type === "create" && onRestore && (
                <button className="btn primary" onClick={() => onRestore(op)}>Edit again</button>
              )}
              {/* Once an order may have reached the server, discarding cannot promise it was not created. */}
              {(failed || !op.attempted) && (
                <button className="btn ghost danger-text" onClick={() => discard(op.key)}>Discard</button>
              )}
            </div>
          </article>
        );
      })}
    </div>
  );
}
