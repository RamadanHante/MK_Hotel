import { useState } from "react";
import { useApi } from "../../hooks/useApi.js";
import { query } from "../../services/api.js";
import { etb } from "../../utils/format.js";
import { displayName } from "../../utils/displayName.js";
import Stats from "./Stats.jsx";

function Table({ head, rows }) {
  if (!rows.length) return <p className="muted">No data for these dates.</p>;
  return (
    <div className="table-wrap"><table>
      <thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody>
    </table></div>
  );
}

export default function ReportsPage() {
  const [range, setRange] = useState({ date_from: "", date_to: "" });
  const [period, setPeriod] = useState("daily");
  const sales = useApi(`/api/admin/reports/sales${query(range)}`);
  const foods = useApi(`/api/admin/reports/foods${query(range)}`);
  const max = Math.max(1, ...(foods.data || []).map((f) => f.quantity));
  const date = (name, label) => (
    <label>{label}<input type="date" value={range[name]} onChange={(e) => setRange({ ...range, [name]: e.target.value })} /></label>
  );

  return (
    <>
      <section className="panel">
        <h1>Sales reports</h1>
        <p className="muted">Calculated from saved orders. Pending and approved orders count as sales; deleted orders do not. Dates use Ethiopian local time.</p>
        <div className="filters">{date("date_from", "From")}{date("date_to", "To")}
          <button className="btn ghost" onClick={() => setRange({ date_from: "", date_to: "" })}>All time</button></div>
      </section>
      {(sales.error || foods.error) && <p className="panel error">{sales.error || foods.error}</p>}
      {sales.data && foods.data && <>
        <Stats s={sales.data.summary} />
        <section className="panel">
          <h2>Sales by date</h2>
          <div className="chips">
            {[["daily", "Daily"], ["weekly", "Weekly (from Monday)"], ["monthly", "Monthly"]].map(([k, t]) => (
              <button key={k} className={`chip ${period === k ? "on" : ""}`} onClick={() => setPeriod(k)}>{t}</button>
            ))}
          </div>
          <Table head={[period === "monthly" ? "Month" : period === "weekly" ? "Week starting" : "Date", "Orders", "Sales"]}
                 rows={sales.data[period].map((r) => [period === "monthly" ? r.period.slice(0, 7) : r.period, r.orders, etb(r.sales)])} />
        </section>
        <section className="panel">
          <h2>Food sales (most ordered first)</h2>
          <Table head={["Food", "Quantity sold", "In orders", "Sales"]}
                 rows={foods.data.map((f) => [f.name,
                   <div className="bar-cell"><span className="bar" style={{ width: `${(f.quantity / max) * 100}px` }} />{f.quantity}</div>,
                   f.orders, etb(f.sales)])} />
        </section>
        <section className="panel">
          <h2>Orders by user</h2>
          <Table head={["User", "Orders", "Sales"]} rows={sales.data.by_user.map((u) => [displayName(u.username), u.orders, etb(u.sales)])} />
        </section>
      </>}
    </>
  );
}
