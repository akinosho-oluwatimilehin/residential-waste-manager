import React from "react";
import { NavLink } from "react-router-dom";
import { Recycle } from "lucide-react";
import { useAuth } from "../auth/AuthContext";

const RESIDENT_LINKS = [
  { to: "/resident", label: "Request Pickup", end: true },
  { to: "/resident/pickups", label: "Previous Pickups", end: false },
  { to: "/resident/support", label: "Support & Complaints", end: false },
  { to: "/resident/profile", label: "Profile & Verification", end: false },
];

export function Layout({ title, children }: { title: string; children: React.ReactNode }) {
  const { user, logout } = useAuth();

  return (
    <div>
      <header className="topbar">
        <div className="brand">
          <Recycle size={20} />
          <span>Lagos WasteOps</span>
          {user && <span className="badge badge-assigned">{user.role.replace("_", " ")}</span>}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.9rem" }}>
          {user && (
            <>
              <span style={{ fontSize: "0.9rem" }}>
                {user.first_name || user.email}
              </span>
              <button className="secondary" onClick={logout}>
                Sign out
              </button>
            </>
          )}
        </div>
      </header>
      {user?.role === "resident" && (
        <nav className="subnav" aria-label="Resident navigation">
          {RESIDENT_LINKS.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              className={({ isActive }) => (isActive ? "active" : "")}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
      )}
      <main className="container">
        <h1 style={{ marginTop: 0 }}>{title}</h1>
        {children}
      </main>
    </div>
  );
}
