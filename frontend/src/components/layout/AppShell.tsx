"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  BarChart3,
  Bell,
  Building2,
  CheckCircle2,
  CopyCheck,
  FilePlus2,
  FileSearch,
  GitBranch,
  LayoutDashboard,
  LogOut,
  MapPin,
  Settings,
  ShieldCheck,
  Users,
} from "lucide-react";
import { apiFetch, mediaUrl } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

interface NotificationItem {
  id: string;
  title: string;
  message_text: string;
  audio_url?: string | null;
  is_read: boolean;
  created_at: string;
}

interface NavItem {
  href: string;
  label: string;
  hint?: string;
  icon: React.ReactNode;
}

export function AppShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [notifOpen, setNotifOpen] = useState(false);

  useEffect(() => {
    if (!user) return;
    apiFetch<NotificationItem[]>("/notifications")
      .then(setNotifications)
      .catch(() => {});
  }, [user]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const markRead = async (id: string) => {
    try {
      await apiFetch(`/notifications/${id}/read`, { method: "PATCH" });
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch {
      // ignore
    }
  };

  const citizenNav: NavItem[] = [
    { href: "/citizen", label: "Dashboard", hint: "Overview & map", icon: <LayoutDashboard className="h-4 w-4" /> },
    { href: "/citizen/submit", label: "Submit Complaint", hint: "Text, photo, voice", icon: <FilePlus2 className="h-4 w-4" /> },
    { href: "/citizen/track", label: "Track Complaints", hint: "Status & timeline", icon: <Activity className="h-4 w-4" /> },
    { href: "/settings", label: "Settings", hint: "Profile & language", icon: <Settings className="h-4 w-4" /> },
  ];

  const officerNav: NavItem[] = [
    { href: "/officer", label: "Ward Dashboard", icon: <LayoutDashboard className="h-4 w-4" /> },
    { href: "/officer/duplicates", label: "Duplicate Verification", icon: <CopyCheck className="h-4 w-4" /> },
    { href: "/officer/assign", label: "Department Assignment", icon: <GitBranch className="h-4 w-4" /> },
    { href: "/officer/verify", label: "Resolution Verification", icon: <CheckCircle2 className="h-4 w-4" /> },
    { href: "/settings", label: "Settings", icon: <Settings className="h-4 w-4" /> },
  ];

  const staffNav: NavItem[] = [
    { href: "/staff", label: "Department Queue", hint: "Start work & send verification", icon: <CheckCircle2 className="h-4 w-4" /> },
    { href: "/settings", label: "Settings", hint: "Profile & language", icon: <Settings className="h-4 w-4" /> },
  ];

  const adminNav: NavItem[] = [
    { href: "/admin", label: "Admin Overview", icon: <LayoutDashboard className="h-4 w-4" /> },
    { href: "/admin/wards", label: "Wards", icon: <MapPin className="h-4 w-4" /> },
    { href: "/admin/departments", label: "Departments", icon: <Building2 className="h-4 w-4" /> },
    { href: "/admin/routing", label: "Routing Rules", icon: <GitBranch className="h-4 w-4" /> },
    { href: "/admin/analytics", label: "Analytics", icon: <BarChart3 className="h-4 w-4" /> },
    { href: "/admin/audit", label: "Audit Logs", icon: <FileSearch className="h-4 w-4" /> },
    { href: "/admin/users", label: "Users & Officers", icon: <Users className="h-4 w-4" /> },
    { href: "/settings", label: "Settings", icon: <Settings className="h-4 w-4" /> },
  ];

  const navItems =
    user?.role === "admin"
      ? adminNav
      : user?.role === "officer"
      ? officerNav
      : user?.role === "staff"
      ? staffNav
      : citizenNav;

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-100 text-slate-700 text-sm">
        Loading CIVICRESOLVE workspace...
      </div>
    );
  }

  if (!user) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-slate-100 px-4">
        <div className="max-w-md w-full bg-white border border-slate-200 rounded-lg p-6 text-center shadow-xs">
          <ShieldCheck className="h-10 w-10 text-teal-700 mx-auto mb-3" />
          <h2 className="text-lg font-semibold text-slate-900">Authentication Required</h2>
          <p className="text-sm text-slate-600 mt-1 mb-4">
            Please sign in to access your CIVICRESOLVE portal.
          </p>
          <Link
            href="/login"
            className="inline-flex items-center justify-center rounded-md bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800"
          >
            Go to Login
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col md:flex-row">
      {/* Authoritative Deep Slate Municipal Sidebar */}
      <aside className="w-full md:w-64 bg-slate-900 text-slate-100 flex flex-col shrink-0">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center gap-2.5">
          <div className="h-8 w-8 rounded-md bg-teal-600 text-white flex items-center justify-center font-bold text-sm">
            CR
          </div>
          <div>
            <Link href="/" className="font-bold text-white tracking-tight block leading-none">
              CIVICRESOLVE
            </Link>
            <span className="text-[11px] uppercase tracking-wider text-teal-400 font-semibold">
              {user.role} Portal
            </span>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-x-auto flex md:flex-col gap-1 md:gap-0">
          {navItems.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium whitespace-nowrap transition-colors ${
                  active
                    ? "bg-slate-800 text-white border-l-2 border-teal-400"
                    : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
                }`}
              >
                <span className={active ? "text-teal-400" : "text-slate-400"}>{item.icon}</span>
                <span className="flex flex-col">
                  <span>{item.label}</span>
                  {item.hint && (
                    <span className="hidden md:block text-[10px] font-normal text-slate-400 leading-tight">
                      {item.hint}
                    </span>
                  )}
                </span>
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 hidden md:block">
          <div className="text-xs font-medium text-white truncate">{user.full_name}</div>
          <div className="text-xs text-slate-400 truncate">{user.email}</div>
          <button
            onClick={() => {
              logout();
              router.push("/login");
            }}
            className="mt-3 w-full inline-flex items-center justify-center gap-2 rounded-md border border-slate-700 bg-slate-800/50 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between gap-4">
          <div>
            <h1 className="text-lg font-semibold text-slate-900">{title}</h1>
            {subtitle && <p className="text-xs text-slate-600 mt-0.5">{subtitle}</p>}
          </div>
          <div className="flex items-center gap-3 relative">
            <button
              type="button"
              onClick={() => setNotifOpen((o) => !o)}
              className="relative inline-flex items-center justify-center rounded-md border border-slate-300 bg-white p-2 text-slate-700 hover:bg-slate-50"
              aria-label="Notifications"
              title="Notifications & Audio Updates"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 h-4 min-w-4 px-1 rounded-full bg-teal-700 text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-11 w-80 sm:w-96 bg-white border border-slate-200 rounded-lg shadow-lg z-50 p-3 max-h-96 overflow-y-auto">
                <div className="font-semibold text-xs text-slate-900 pb-2 border-b border-slate-200">
                  Notifications ({unreadCount} unread)
                </div>
                {notifications.length === 0 ? (
                  <p className="text-xs text-slate-500 py-4 text-center">No notifications yet.</p>
                ) : (
                  <div className="divide-y divide-slate-100">
                    {notifications.map((n) => (
                      <div key={n.id} className={`py-2.5 text-xs ${n.is_read ? "opacity-70" : ""}`}>
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-slate-900">{n.title}</span>
                          {!n.is_read && (
                            <button
                              type="button"
                              onClick={() => markRead(n.id)}
                              className="text-[11px] text-teal-700 font-semibold hover:underline"
                            >
                              Mark read
                            </button>
                          )}
                        </div>
                        <p className="text-slate-600 mt-1">{n.message_text}</p>
                        {n.audio_url && (
                          <audio controls src={mediaUrl(n.audio_url)} className="mt-2 w-full h-8" />
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <button
              onClick={() => {
                logout();
                router.push("/login");
              }}
              className="md:hidden inline-flex items-center gap-1 rounded-md border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <LogOut className="h-3.5 w-3.5" />
              Out
            </button>
          </div>
        </header>
        <main className="flex-1 p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
