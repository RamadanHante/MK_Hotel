import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { useApi } from "../hooks/useApi.js";
import { setServerTime } from "../hooks/useNow.js";
import OrderCard from "../features/orders/OrderCard.jsx";

export default function OrderPage() {
  const { id } = useParams();
  const { data, error } = useApi(`/api/orders/${Number(id) || 0}`);
  useEffect(() => { if (data) setServerTime(data.server_time); }, [data]);
  return (
    <div className="narrow">
      <p><Link className="btn ghost" to="/">← Back to orders</Link></p>
      {error && <p className="panel error">{error}</p>}
      {!data && !error && <p className="panel">Loading…</p>}
      {data && !error && <OrderCard order={data} />}
    </div>
  );
}
