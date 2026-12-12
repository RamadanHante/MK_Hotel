import { useEffect, useState } from "react";
import { useApp } from "../context/AppContext.jsx";
import { useOrders } from "../hooks/useOrders.js";
import { kv } from "../services/storage.js";
import CombinationBuilder, { emptyCombos } from "../features/orders/CombinationBuilder.jsx";
import OrderCard from "../features/orders/OrderCard.jsx";
import PendingList from "../features/orders/PendingList.jsx";
import { orderTotal, toPayload } from "../utils/calc.js";
import { etb } from "../utils/format.js";

export default function DashboardPage() {
  const { user, foods, submit, discard, pending } = useApp();
  const draftKey = `draft:${user.username}`;
  const [combos, setCombos] = useState(emptyCombos);
  const [loaded, setLoaded] = useState(false);
  const [tab, setTab] = useState("orders");
  const { items, total, loading, error, stale } = useOrders({ view: "active", page_size: 100 }, "active-orders");

  useEffect(() => { kv.get(draftKey).then((d) => { if (d) setCombos(d); setLoaded(true); }); }, [draftKey]);
  useEffect(() => { if (loaded) kv.set(draftKey, combos); }, [combos, loaded, draftKey]);

  const create = async (orderCombos = combos) => {
    const prices = Object.fromEntries(foods.map((f) => [f.id, f.price]));
    const outcome = await submit("create", {
      payload: toPayload(orderCombos), estimate: orderTotal(orderCombos, (id) => prices[id] || 0),
    });
    if (outcome.status !== "rejected") {
      setCombos(emptyCombos());
      setTab("orders");
      window.scrollTo(0, 0);
    }
  };

  const restore = (op) => {
    setCombos(op.payload.combinations.map((c) => ({ lines: c.items.map((i) => ({ ...i })) })));
    discard(op.key);
    setTab("new");
  };

  const startOrder = () => {
    setTab("new");
    requestAnimationFrame(() => document.getElementById("new-order")?.scrollIntoView({ behavior: "smooth" }));
  };

  const hasOrders = items.length > 0 || pending.length > 0;

  return (
    <div className="dashboard">
      <section id="new-order" className={`panel col-new create-order-panel ${tab === "new" ? "show" : ""}`}>
        {loaded && (
          <CombinationBuilder mode="create" foods={foods} combos={combos} onChange={setCombos} onSubmit={create}
                              submitLabel="Create Order" />
        )}
      </section>
      <section className={`col-orders ${tab === "orders" ? "show" : ""} ${!hasOrders ? "empty-orders" : ""}`}>
        {hasOrders && (
          <div className="orders-toolbar">
            <button type="button" className="btn gold small" onClick={startOrder}>＋ New order</button>
          </div>
        )}
        {stale && <p className="notice panel">Showing the last saved copy. {error}</p>}
        <PendingList onRestore={restore} />
        {loading && <p className="panel">Loading orders…</p>}
        {!loading && !items.length && !pending.length && (
          <div className="empty-state panel">
            <span className="empty-mark" aria-hidden="true">MK</span>
            <h3>No active orders yet</h3>
            <p className="muted">Start an order to add it to the shared board.</p>
            <button type="button" className="btn primary" onClick={startOrder}>＋ Create first order</button>
          </div>
        )}
        <div className="order-grid">{items.map((o) => <OrderCard key={o.id} order={o} />)}</div>
        {total > items.length && <p className="panel">Showing the newest {items.length}. See History for the rest.</p>}
      </section>
    </div>
  );
}
