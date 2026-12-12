import { etb } from "../../utils/format.js";

export default function Stats({ s, extra = [] }) {
  const tiles = [
    ["Total orders", s.total_orders], ["Pending orders", s.pending_orders],
    ["Approved orders", s.approved_orders], ["Total sales", etb(s.total_sales)],
    ["Approved sales", etb(s.approved_sales)], ["Pending sales", etb(s.pending_sales)],
    ["Items sold", s.items_sold], ...extra,
    ["Deleted (not in totals)", `${s.deleted_orders} · ${etb(s.deleted_value)}`],
  ];
  return (
    <div className="stats">
      {tiles.map(([label, value]) => (
        <div className="panel stat" key={label}><small>{label}</small><strong>{value}</strong></div>
      ))}
    </div>
  );
}
