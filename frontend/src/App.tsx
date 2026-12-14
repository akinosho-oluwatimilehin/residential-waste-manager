import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { AdminDashboard } from "./pages/admin/AdminDashboard";
import { DriverDashboard } from "./pages/driver/DriverDashboard";
import { PSPDashboard } from "./pages/psp/PSPDashboard";
import { ResidentDashboard } from "./pages/resident/ResidentDashboard";
import { ResidentPreviousPickupsPage } from "./pages/resident/ResidentPreviousPickupsPage";
import { ResidentProfilePage } from "./pages/resident/ResidentProfilePage";
import { ResidentSupportPage } from "./pages/resident/ResidentSupportPage";
import type { UserRole } from "./types";

function RoleRoute({ roles, children }: { roles: UserRole[]; children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="container">Loading session...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (!roles.includes(user.role)) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <div className="container">Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  const map: Record<UserRole, string> = {
    resident: "/resident",
    psp_manager: "/psp",
    driver: "/driver",
    admin: "/admin",
  };
  return <Navigate to={map[user.role]} replace />;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomeRedirect />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/resident"
            element={
              <RoleRoute roles={["resident"]}>
                <ResidentDashboard />
              </RoleRoute>
            }
          />
          <Route
            path="/resident/pickups"
            element={
              <RoleRoute roles={["resident"]}>
                <ResidentPreviousPickupsPage />
              </RoleRoute>
            }
          />
          <Route
            path="/resident/support"
            element={
              <RoleRoute roles={["resident"]}>
                <ResidentSupportPage />
              </RoleRoute>
            }
          />
          <Route
            path="/resident/profile"
            element={
              <RoleRoute roles={["resident"]}>
                <ResidentProfilePage />
              </RoleRoute>
            }
          />
          <Route
            path="/psp"
            element={
              <RoleRoute roles={["psp_manager"]}>
                <PSPDashboard />
              </RoleRoute>
            }
          />
          <Route
            path="/driver"
            element={
              <RoleRoute roles={["driver"]}>
                <DriverDashboard />
              </RoleRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <RoleRoute roles={["admin"]}>
                <AdminDashboard />
              </RoleRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
