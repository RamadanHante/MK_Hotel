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

  const create = async () => {
    const prices = Object.fromEntries(foods.map((f) => [f.id, f.price]));
    const outcome = await submit("create", {
      payload: toPayload(combos), estimate: orderTotal(combos, (id) => prices[id] || 0),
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

  const waiting = items.filter((o) => o.status === "pending").length;
  const value = items.reduce((sum, o) => sum + o.total, 0);

  return (
    <>
      <div className="tabs" role="tablist">
        <button role="tab" aria-selected={tab === "new"} onClick={() => setTab("new")}>New order</button>
        <button role="tab" aria-selected={tab === "orders"} onClick={() => setTab("orders")}>
          Orders ({items.length + pending.length})
        </button>
      </div>
      <div className="dashboard">
        <section className={`panel col-new ${tab === "new" ? "show" : ""}`}>
          <h2>New order</h2>
          {loaded && (
            <CombinationBuilder foods={foods} combos={combos} onChange={setCombos} onSubmit={create}
                                onCancel={() => { setCombos(emptyCombos()); setTab("orders"); }}
                                submitLabel="Create Order" />
          )}
        </section>
        <section className={`col-orders ${tab === "orders" ? "show" : ""}`}>
          <div className="summary panel">
            <h2>Active orders</h2>
            <span><strong>{total}</strong> orders</span>
            <span><strong>{waiting}</strong> pending</span>
            <span><strong>{etb(value)}</strong> {total > items.length ? "shown" : "total"}</span>
          </div>
          {stale && <p className="notice panel">Showing the last saved copy. {error}</p>}
          <PendingList onRestore={restore} />
          {loading && <p className="panel">Loading orders…</p>}
          {!loading && !items.length && !pending.length && <p className="panel">No active orders yet.</p>}
          <div className="order-grid">{items.map((o) => <OrderCard key={o.id} order={o} />)}</div>
          {total > items.length && <p className="panel">Showing the newest {items.length}. See History for the rest.</p>}
        </section>
      </div>
    </>
  );
}
