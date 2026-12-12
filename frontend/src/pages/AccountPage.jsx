import { useState } from "react";
import { api } from "../services/api.js";
import { useApp } from "../context/AppContext.jsx";

export default function AccountPage() {
  const { notify } = useApp();
  const [form, setForm] = useState({ current_password: "", new_password: "", repeat: "" });
  const [error, setError] = useState(null);
  const field = (name) => ({
    type: "password", required: true, value: form[name],
    onChange: (e) => setForm({ ...form, [name]: e.target.value }),
  });
  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    if (form.new_password !== form.repeat) return setError("The new passwords do not match.");
    try {
      await api("/api/auth/change-password", {
        method: "POST",
        body: { current_password: form.current_password, new_password: form.new_password },
      });
      setForm({ current_password: "", new_password: "", repeat: "" });
      notify("Password changed.");
    } catch (err) {
      setError(err.message);
    }
  };
  return (
    <form className="panel narrow" onSubmit={submit}>
      <h1>Change password</h1>
      <label>Current password<input {...field("current_password")} autoComplete="current-password" /></label>
      <label>New password (at least 8 characters)<input {...field("new_password")} minLength={8} autoComplete="new-password" /></label>
      <label>Repeat new password<input {...field("repeat")} minLength={8} autoComplete="new-password" /></label>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="btn gold">Save password</button>
    </form>
  );
}
