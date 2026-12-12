import { useEffect } from "react";
import { useApi } from "../../hooks/useApi.js";
import { setServerTime } from "../../hooks/useNow.js";
import OrderCard from "../orders/OrderCard.jsx";
import ActivityList from "./ActivityList.jsx";
import Stats from "./Stats.jsx";

export default function OverviewPage() {
  const { data, error } = useApi("/api/admin/dashboard");
  useEffect(() => { if (data) setServerTime(data.server_time); }, [data]);
  if (!data) return <p className="panel">{error || "Loading…"}</p>;
  return (
    <>
      {error && <p className="panel error">{error}</p>}
      <h1 className="page-title">Administrator dashboard</h1>
      <Stats s={data} extra={[["Active accounts", data.active_users], ["Online now", data.online_users.length]]} />
      <div className="two">
        <section>
          <h2 className="page-title">Recent orders</h2>
          {data.recent_orders.map((o) => <OrderCard key={o.id} order={o} />)}
        </section>
        <section className="panel">
          <h2>Recent activities</h2>
          <ActivityList items={data.recent_activities} />
        </section>
      </div>
    </>
  );
}
