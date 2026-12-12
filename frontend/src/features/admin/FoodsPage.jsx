import { useState } from "react";
import { api } from "../../services/api.js";
import { useApp } from "../../context/AppContext.jsx";
import { useApi } from "../../hooks/useApi.js";
import Modal from "../../components/Modal.jsx";
import { etb } from "../../utils/format.js";

export default function FoodsPage() {
  const { foods, notify, loadFoods } = useApp();
  const { data: sales } = useApi("/api/admin/reports/foods");
  const [form, setForm] = useState(null);
  const [confirm, setConfirm] = useState(null);
  const [busy, setBusy] = useState(false);
  const [search, setSearch] = useState("");
  const sold = Object.fromEntries((sales || []).map((s) => [s.food_id, s]));
  const categories = [...new Set(foods.map((f) => f.category).filter(Boolean))];

  const send = async (path, method, body, message) => {
    setBusy(true);
    try {
      await api(path, { method, body });
      notify(message);
      loadFoods();
      setForm(null);
      setConfirm(null);
    } catch (e) {
      notify(e.message, "error");
    }
    setBusy(false);
  };
  const toBody = (f) => ({ name: f.name, price: Number(f.price), category: f.category || null, is_active: f.is_active });
  const save = (e) => {
    e.preventDefault();
    send(form.id ? `/api/foods/${form.id}` : "/api/foods", form.id ? "PUT" : "POST", toBody(form), "Food saved.");
  };

  return (
    <section className="panel">
      <div className="split"><h1>Food management</h1>
        <button className="btn gold" onClick={() => setForm({ name: "", price: "", category: "", is_active: true })}>＋ Add food</button></div>
      <p className="muted">Price changes apply to new orders only.</p>
      <input type="search" placeholder="Search food…" aria-label="Search food" value={search} onChange={(e) => setSearch(e.target.value)} />
      <div className="table-wrap">
        <table className="stack">
          <thead><tr><th>Food</th><th>Category</th><th>Price</th><th>Sold</th><th>Sales</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>
            {foods.filter((f) => f.name.toLowerCase().includes(search.toLowerCase())).map((f) => (
              <tr key={f.id} className={f.is_active ? "" : "inactive"}>
                <td><strong>{f.name}</strong></td>
                <td data-label="Category">{f.category || "—"}</td>
                <td data-label="Price">{etb(f.price)}</td>
                <td data-label="Sold">{sold[f.id]?.quantity || 0}</td>
                <td data-label="Sales">{etb(sold[f.id]?.sales || 0)}</td>
                <td data-label="Status">{f.is_active ? "Active" : "Inactive"}</td>
                <td className="actions">
                  <button className="btn primary small" onClick={() => setForm({ ...f, category: f.category || "" })}>Edit</button>
                  {f.is_active
                    ? <button className="btn danger small" onClick={() => setConfirm(f)}>Deactivate</button>
                    : <button className="btn green small" disabled={busy} onClick={() => send(`/api/foods/${f.id}`, "PUT", toBody({ ...f, is_active: true }), "Food activated.")}>Activate</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {form && (
        <Modal title={form.id ? "Edit food" : "Add food"} onClose={() => setForm(null)}>
          <form onSubmit={save}>
            <label>Name<input required maxLength={100} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
            <label>Price (ETB)<input type="number" required min="0.01" max="1000000" step="0.01" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} /></label>
            <label>Category<input list="categories" maxLength={60} value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} /></label>
            <datalist id="categories">{categories.map((c) => <option key={c} value={c} />)}</datalist>
            <label className="check"><input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} /> Active (can be ordered)</label>
            <button className="btn gold" disabled={busy}>Save food</button>
          </form>
        </Modal>
      )}
      {confirm && (
        <Modal title={`Deactivate ${confirm.name}?`} onClose={() => setConfirm(null)}
               footer={<button className="btn danger grow" disabled={busy} onClick={() => send(`/api/foods/${confirm.id}`, "DELETE", undefined, "Food deactivated.")}>Deactivate</button>}>
          <p>Staff will not be able to add it to new orders. Old orders are not changed.</p>
        </Modal>
      )}
    </section>
  );
}
