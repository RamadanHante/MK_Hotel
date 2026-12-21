import { NavLink, Outlet } from "react-router-dom";
import { useApp } from "../context/AppContext.jsx";
import { displayName } from "../utils/displayName.js";

export default function AppLayout() {
  const { user, online, live, pending, logout, toasts } = useApp();
  const admin = user.role === "admin";
  const links = [
    ["/", "Orders"], ["/menu", "Menu"], ["/history", "History"],
    ...(admin ? [["/admin", "Dashboard"], ["/admin/foods", "Food"], ["/admin/reports", "Reports"],
      ["/admin/activity", "Activity"], ["/admin/users", "Accounts"],
      ["/admin/data-management", "Data Management"]] : []),
    ["/account", "My account"],
  ];
  const connection = !online ? ["off", "Offline"] : live ? ["on", "Online · live"] : ["wait", "Reconnecting…"];
  return (
    <>
      <header className="topbar">
        <div className="topbar-main">
          <div className="brand">
            <span className="monogram">MK</span>
            <div className="brand-copy"><strong>Metama Keenyaa Hotel</strong><small>Food ordering</small></div>
          </div>
          <div className="topbar-tools">
            <span className={`conn ${connection[0]}`} role="status">{connection[1]}</span>
            <div className="who"><strong>{displayName(user.username)}</strong><small>{admin ? "Administrator" : "Staff"}</small></div>
            <button className="btn ghost small light" onClick={logout}>Logout</button>
          </div>
        </div>
        <nav className="app-nav" aria-label="Main navigation">
          {links.map(([to, text]) => <NavLink key={to} to={to} end={to === "/" || to === "/admin"}>{text}</NavLink>)}
        </nav>
      </header>
      {!online && (
        <div className="offline-banner" role="alert">
          You are offline. You see saved data. New orders are kept as pending until the server confirms them.
          {pending.length ? ` Waiting: ${pending.length}.` : ""}
        </div>
      )}
      <main><Outlet /></main>
      <div className="toasts" aria-live="polite">
        {toasts.map((t) => <div key={t.id} className={`toast ${t.type}`}>{t.message}</div>)}
      </div>
    </>
  );
}
