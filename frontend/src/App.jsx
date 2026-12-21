import { Navigate, Route, Routes } from "react-router-dom";
import { useApp } from "./context/AppContext.jsx";
import AppLayout from "./layouts/AppLayout.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import MenuPage from "./pages/MenuPage.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";
import OrderPage from "./pages/OrderPage.jsx";
import EditOrderPage from "./pages/EditOrderPage.jsx";
import AccountPage from "./pages/AccountPage.jsx";
import OverviewPage from "./features/admin/OverviewPage.jsx";
import FoodsPage from "./features/admin/FoodsPage.jsx";
import ReportsPage from "./features/admin/ReportsPage.jsx";
import ActivityPage from "./features/admin/ActivityPage.jsx";
import UsersPage from "./features/admin/UsersPage.jsx";
import DataManagementPage from "./features/admin/DataManagementPage.jsx";

const adminOnly = (user, page) => (user.role === "admin" ? page : <Navigate to="/" replace />);

export default function App() {
  const { user, booting } = useApp();
  if (booting) return <div className="boot">Loading MK Hotel…</div>;
  if (!user) return <LoginPage />;
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/menu" element={<MenuPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/orders/:id" element={<OrderPage />} />
        <Route path="/orders/:id/edit" element={<EditOrderPage />} />
        <Route path="/account" element={<AccountPage />} />
        <Route path="/admin" element={adminOnly(user, <OverviewPage />)} />
        <Route path="/admin/foods" element={adminOnly(user, <FoodsPage />)} />
        <Route path="/admin/reports" element={adminOnly(user, <ReportsPage />)} />
        <Route path="/admin/activity" element={adminOnly(user, <ActivityPage />)} />
        <Route path="/admin/users" element={adminOnly(user, <UsersPage />)} />
        <Route path="/admin/data-management" element={adminOnly(user, <DataManagementPage />)} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
