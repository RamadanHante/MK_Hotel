import { useState } from "react";
import { useApp } from "../context/AppContext.jsx";
import { useOrders } from "../hooks/useOrders.js";
import OrderCard from "../features/orders/OrderCard.jsx";
import Pager from "../components/Pager.jsx";
import { displayName } from "../utils/displayName.js";

const blank = { view: "history", number: "", creator: "", status: "", date_from: "", date_to: "" };

export default function HistoryPage() {
  const { user } = useApp();
  const [filters, setFilters] = useState(blank);
  const [page, setPage] = useState(1);
  const { items, total, loading, error } = useOrders({ ...filters, page, page_size: 12 });
  const field = (name) => ({
    value: filters[name],
    onChange: (e) => { setFilters({ ...filters, [name]: e.target.value }); setPage(1); },
  });

  return (
    <>
      <section className="panel">
        <h1>{user.role === "admin" ? "All orders" : "Order history"}</h1>
        <div className="filters">
          <label>AJAJA number<input inputMode="numeric" placeholder="e.g. 12" value={filters.number}
            onChange={(e) => { setFilters({ ...filters, number: e.target.value.replace(/\D/g, "").slice(0, 12) }); setPage(1); }} /></label>
          <label>Creator<select {...field("creator")}>
            <option value="">All</option>
            {["MKHotelA", "MKHotelB", "MKHotelC", "MKHotelD"].map((u) => <option key={u} value={u}>{displayName(u)}</option>)}
          </select></label>
          <label>Status<select {...field("status")}>
            <option value="">All</option><option value="pending">Pending</option><option value="approved">Approved</option>
          </select></label>
          <label>From<input type="date" {...field("date_from")} /></label>
          <label>To<input type="date" {...field("date_to")} /></label>
          {user.role === "admin" && (
            <label>Records<select {...field("view")}>
              <option value="history">Current</option><option value="deleted">Deleted</option>
            </select></label>
          )}
          <button className="btn ghost" onClick={() => { setFilters(blank); setPage(1); }}>Clear filters</button>
        </div>
      </section>
      {error && <p className="panel error">{error}</p>}
      {loading && <p className="panel">Loading…</p>}
      {!loading && !items.length && !error && <p className="panel">No orders match.</p>}
      <div className="order-grid">{items.map((o) => <OrderCard key={o.id} order={o} />)}</div>
      <Pager page={page} pageSize={12} total={total} onPage={setPage} />
    </>
  );
}
