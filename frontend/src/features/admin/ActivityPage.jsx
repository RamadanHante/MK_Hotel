import { useState } from "react";
import { useApi } from "../../hooks/useApi.js";
import { query } from "../../services/api.js";
import Pager from "../../components/Pager.jsx";
import ActivityList from "./ActivityList.jsx";
import { displayName } from "../../utils/displayName.js";

export default function ActivityPage() {
  const [tab, setTab] = useState("activities");
  const [username, setUsername] = useState("");
  const [page, setPage] = useState(1);
  const url = tab === "activities"
    ? `/api/admin/activities${query({ username, page })}`
    : `/api/admin/audit-logs${query({ page })}`;
  const { data, error } = useApi(url);
  const change = (t) => { setTab(t); setPage(1); };
  return (
    <section className="panel">
      <h1>Activity and audit history</h1>
      <div className="chips">
        <button className={`chip ${tab === "activities" ? "on" : ""}`} onClick={() => change("activities")}>Order activity</button>
        <button className={`chip ${tab === "audit" ? "on" : ""}`} onClick={() => change("audit")}>Full audit log</button>
      </div>
      {tab === "activities" && (
        <label>User<select value={username} onChange={(e) => { setUsername(e.target.value); setPage(1); }}>
          <option value="">All users</option>
          {["MKHotelA", "MKHotelB", "MKHotelC", "MKHotelD"].map((u) => <option key={u} value={u}>{displayName(u)}</option>)}
        </select></label>
      )}
      {error && <p className="error">{error}</p>}
      {data ? <ActivityList items={data.items} details /> : <p>Loading…</p>}
      {data && <Pager page={page} pageSize={data.page_size} total={data.total} onPage={setPage} />}
    </section>
  );
}
