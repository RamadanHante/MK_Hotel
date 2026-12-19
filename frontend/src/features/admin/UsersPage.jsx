import { useState } from "react";
import { api } from "../../services/api.js";
import { useApp } from "../../context/AppContext.jsx";
import { useApi } from "../../hooks/useApi.js";
import Modal from "../../components/Modal.jsx";
import { displayName } from "../../utils/displayName.js";

export default function UsersPage() {
  const { user, notify } = useApp();
  const { data, error, reload } = useApi("/api/admin/users");
  const [dialog, setDialog] = useState(null);
  const [password, setPassword] = useState("");

  const update = async (target, body, message) => {
    try {
      await api(`/api/admin/users/${target.id}`, { method: "PUT", body });
      notify(message);
      setDialog(null);
      setPassword("");
      reload();
    } catch (e) {
      notify(e.message, "error");
    }
  };

  return (
    <section className="panel">
      <h1>Accounts</h1>
      {error && <p className="error">{error}</p>}
      <div className="table-wrap"><table className="stack">
        <thead><tr><th>Display name</th><th>Role</th><th>Status</th><th>Online</th><th>Actions</th></tr></thead>
        <tbody>
          {(data || []).map((u) => (
            <tr key={u.id}>
              <td><strong>{displayName(u.username)}</strong></td>
              <td data-label="Role">{u.role === "admin" ? "Administrator" : "Staff"}</td>
              <td data-label="Status">{u.is_active ? "Active" : "Inactive"}</td>
              <td data-label="Online">{u.online ? "● Online" : "—"}</td>
              <td className="actions">
                {u.id === user.id ? <span className="muted">Use “My account”</span> : <>
                  <button className="btn primary small" onClick={() => setDialog({ type: "password", u })}>Reset password</button>
                  {u.is_active
                    ? <button className="btn danger small" onClick={() => setDialog({ type: "off", u })}>Deactivate</button>
                    : <button className="btn green small" onClick={() => update(u, { is_active: true }, "Account activated.")}>Activate</button>}
                </>}
              </td>
            </tr>
          ))}
        </tbody>
      </table></div>
      {dialog?.type === "password" && (
        <Modal title={`New password for ${displayName(dialog.u.username)}`} onClose={() => setDialog(null)}>
          <form onSubmit={(e) => { e.preventDefault(); update(dialog.u, { new_password: password }, "Password reset."); }}>
            <label>New password (at least 8 characters)<input type="password" minLength={8} required value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" /></label>
            <button className="btn gold">Save</button>
          </form>
        </Modal>
      )}
      {dialog?.type === "off" && (
        <Modal title={`Deactivate ${displayName(dialog.u.username)}?`} onClose={() => setDialog(null)}
               footer={<button className="btn danger grow" onClick={() => update(dialog.u, { is_active: false }, "Account deactivated.")}>Deactivate</button>}>
          <p>The person is signed out immediately and cannot log in until reactivated.</p>
        </Modal>
      )}
    </section>
  );
}
