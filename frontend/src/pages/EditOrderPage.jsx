import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../services/api.js";
import { kv } from "../services/storage.js";
import { useApp } from "../context/AppContext.jsx";
import CombinationBuilder from "../features/orders/CombinationBuilder.jsx";
import { toPayload } from "../utils/calc.js";

export default function EditOrderPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { foods, submit } = useApp();
  // Loaded once: a live update must not replace what the person is typing.
  // The version check on the server catches anyone else's change.
  const [order, setOrder] = useState(null);
  const [combos, setCombos] = useState([]);
  const [error, setError] = useState(null);
  const [round, setRound] = useState(0);

  useEffect(() => {
    const show = (data) => {
      setOrder(data);
      setError(data.can_edit ? null : data.permission_message);
      setCombos(data.combinations.map((c) => ({
        lines: c.items.map((i) => ({ food_id: i.food_id, quantity: i.quantity })),
      })));
    };
    api(`/api/orders/${Number(id) || 0}`).then(show).catch(async (e) => {
      // Offline: edit the saved copy. The server still checks permission and version later.
      const cached = e.retryable && (await kv.get("active-orders"))?.items.find((o) => o.id === Number(id));
      if (cached) show(cached);
      else setError(e.message);
    });
  }, [id, round]);

  if (!order) return <p className="panel">{error || "Loading…"}</p>;
  const kept = Object.fromEntries(order.combinations.flatMap((c) =>
    c.items.map((i) => [i.food_id, { name: i.name, price: i.unit_price }])));

  const save = async () => {
    const outcome = await submit("edit", {
      orderId: order.id, label: order.label,
      payload: { ...toPayload(combos), version: order.version },
    });
    if (outcome.status !== "rejected") navigate("/");
    else if (outcome.error.code === "version_conflict") setRound((n) => n + 1);
    else setError(outcome.error.message);
  };

  return (
    <section className="panel narrow">
      <h1>Edit {order.label}</h1>
      <p className="muted">Food already on this order keeps its original price.
        {order.approvals.length ? " Saving will set the order back to Pending." : ""}</p>
      {error && <p className="error" role="alert">{error}</p>}
      {order.can_edit && (
        <CombinationBuilder foods={foods} combos={combos} onChange={setCombos} kept={kept}
                            onSubmit={save} onCancel={() => navigate(-1)} submitLabel="Save Changes" />
      )}
    </section>
  );
}
