import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../../context/AuthContext';
import { Logo } from './Logo';
import {
  Bell,
  Calendar,
  LogOut,
  ExternalLink,
  Menu,
  ChevronDown,
} from 'lucide-react';
import { AppNotification } from '../../types';
import { api } from '../../services/api';

interface HeaderProps {
  onToggleSidebar?: () => void;
  onNavigateCandidate?: (candidateId: string) => void;
  onNavigateNotifications?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  onToggleSidebar,
  onNavigateCandidate,
  onNavigateNotifications,
}) => {
  const { currentUser, greeting, logout } = useAuth();
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [isNotifOpen, setIsNotifOpen] = useState(false);
  const [isProfileOpen, setIsProfileOpen] = useState(false);

  const notifRef = useRef<HTMLDivElement>(null);
  const profileRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const fetchNotifs = async () => {
      const list = await api.getNotifications();
      setNotifications(list);
    };
    fetchNotifs();
  }, [currentUser]);

  // Handle outside clicks
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (notifRef.current && !notifRef.current.contains(event.target as Node)) {
        setIsNotifOpen(false);
      }
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setIsProfileOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const unreadCount = notifications.filter((n) => !n.isRead).length;

  const formattedDate = new Intl.DateTimeFormat('en-US', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(new Date());

  const handleMarkAllRead = async () => {
    await api.markAllNotificationsRead();
    setNotifications((prev) => prev.map((n) => ({ ...n, isRead: true })));
  };

  const handleNotifClick = async (notif: AppNotification) => {
    if (!notif.isRead) {
      await api.markNotificationRead(notif.id);
      setNotifications((prev) =>
        prev.map((n) => (n.id === notif.id ? { ...n, isRead: true } : n))
      );
    }
    setIsNotifOpen(false);
    if (notif.candidateId && onNavigateCandidate) {
      onNavigateCandidate(notif.candidateId);
    } else if (onNavigateNotifications) {
      onNavigateNotifications();
    }
  };

  if (!currentUser) return null;

  return (
    <header className="sticky top-0 z-30 bg-[#2D186B] text-white border-b-3 border-[#F57C00] shadow-md">
      <div className="px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        {/* Left: Mobile Toggle & Header Logo Wordmark */}
        <div className="flex items-center gap-3">
          <button
            onClick={onToggleSidebar}
            className="lg:hidden p-2 rounded-lg text-purple-200 hover:text-white hover:bg-purple-800/50 transition"
            aria-label="Toggle navigation"
          >
            <Menu className="w-5 h-5" />
          </button>

          <div className="hidden sm:block">
            <Logo variant="light" size="sm" showSubtitle={false} />
          </div>
        </div>

        {/* Center: Recruiter Dynamic Identity Banner */}
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex flex-col text-left">
            <div className="flex items-center gap-2">
              <span className="font-bold text-white text-sm md:text-base tracking-tight truncate">
                {greeting}
              </span>
              <span className="hidden md:inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-bold bg-[#F57C00] text-white shadow-2xs">
                {currentUser.role === 'super_admin' ? 'Admin' : currentUser.role === 'manager' ? 'Delivery Manager' : 'Recruiter'}
              </span>
              <span className="hidden lg:inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-mono text-purple-200 bg-purple-900/60 border border-purple-700/60">
                {currentUser.employeeId}
              </span>
            </div>
            <div className="hidden sm:flex items-center gap-3 text-xs text-purple-200/80 mt-0.5">
              <span className="flex items-center gap-1">
                <Calendar className="w-3 h-3 text-[#F57C00]" />
                {formattedDate}
              </span>
              <span className="hidden xl:inline text-purple-400">•</span>
              <span className="hidden xl:inline truncate max-w-xs">{currentUser.department}</span>
            </div>
          </div>
        </div>

        {/* Right: Actions, Notifications & Profile */}
        <div className="flex items-center gap-2 sm:gap-3">
          {/* Real-time Notifications Bell */}
          <div className="relative" ref={notifRef}>
            <button
              onClick={() => setIsNotifOpen(!isNotifOpen)}
              className="relative p-2 rounded-lg text-purple-200 hover:text-white hover:bg-purple-800/50 transition"
              aria-label="View notifications"
            >
              <Bell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute top-1.5 right-1.5 flex h-4 w-4 items-center justify-center rounded-full bg-[#F57C00] text-[10px] font-black text-white shadow-xs animate-bounce">
                  {unreadCount}
                </span>
              )}
            </button>

            {isNotifOpen && (
              <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-white text-slate-800 rounded-xl shadow-2xl border border-slate-200 z-50 overflow-hidden animate-in fade-in slide-in-from-top-2 duration-150">
                <div className="px-4 py-3 bg-purple-50/70 border-b border-purple-100 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-[#3B2384] text-sm">Notifications</span>
                    {unreadCount > 0 && (
                      <span className="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-[#F57C00] text-white">
                        {unreadCount} new
                      </span>
                    )}
                  </div>
                  {unreadCount > 0 && (
                    <button
                      onClick={handleMarkAllRead}
                      className="text-xs text-[#3B2384] hover:text-[#28165F] font-semibold transition"
                    >
                      Mark all read
                    </button>
                  )}
                </div>

                <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
                  {notifications.length === 0 ? (
                    <div className="p-6 text-center text-xs text-slate-500">
                      No notifications yet
                    </div>
                  ) : (
                    notifications.map((notif) => (
                      <div
                        key={notif.id}
                        onClick={() => handleNotifClick(notif)}
                        className={`p-3 text-left hover:bg-slate-50 cursor-pointer transition flex items-start gap-3 ${
                          !notif.isRead ? 'bg-purple-50/40' : ''
                        }`}
                      >
                        <div className="mt-0.5 shrink-0">
                          <span
                            className={`w-2 h-2 rounded-full inline-block ${
                              !notif.isRead ? 'bg-[#F57C00]' : 'bg-transparent'
                            }`}
                          />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-xs font-semibold text-slate-900 truncate">
                            {notif.title}
                          </p>
                          <p className="text-xs text-slate-600 line-clamp-2 mt-0.5">
                            {notif.message}
                          </p>
                          <p className="text-[10px] text-slate-400 mt-1">
                            {notif.timestamp}
                          </p>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <div className="p-2 border-t border-slate-100 bg-slate-50 text-center">
                  <button
                    onClick={() => {
                      setIsNotifOpen(false);
                      if (onNavigateNotifications) onNavigateNotifications();
                    }}
                    className="text-xs font-semibold text-[#3B2384] hover:text-[#28165F] flex items-center justify-center gap-1 mx-auto"
                  >
                    <span>View all notifications</span>
                    <ExternalLink className="w-3 h-3" />
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* User Profile Avatar & Dropdown */}
          <div className="relative" ref={profileRef}>
            <button
              onClick={() => setIsProfileOpen(!isProfileOpen)}
              className="flex items-center gap-2 p-1 rounded-lg hover:bg-purple-800/40 transition"
            >
              <div className="w-8 h-8 rounded-full bg-[#F57C00] text-white flex items-center justify-center font-bold text-xs ring-2 ring-white/30">
                {currentUser.initials}
              </div>
              <ChevronDown className="w-3.5 h-3.5 text-purple-200 hidden sm:block" />
            </button>

            {isProfileOpen && (
              <div className="absolute right-0 mt-2 w-64 bg-white text-slate-800 rounded-xl shadow-2xl border border-slate-200 py-2 z-50 animate-in fade-in slide-in-from-top-2 duration-150">
                <div className="px-4 py-2 border-b border-slate-100">
                  <p className="font-bold text-slate-900 text-sm">{currentUser.name}</p>
                  <p className="text-xs text-slate-500 truncate">{currentUser.email}</p>
                  <span className="inline-block mt-1 text-[10px] font-mono px-1.5 py-0.5 rounded bg-purple-50 text-[#3B2384] font-semibold">
                    ID: {currentUser.employeeId}
                  </span>
                </div>

                <div className="py-1">
                  <button
                    onClick={() => {
                      setIsProfileOpen(false);
                      if (onNavigateNotifications) onNavigateNotifications();
                    }}
                    className="w-full text-left px-4 py-2 text-xs text-slate-700 hover:bg-slate-50 flex items-center gap-2"
                  >
                    <Bell className="w-4 h-4 text-slate-400" />
                    <span>Notification Center</span>
                  </button>
                </div>

                <div className="border-t border-slate-100 pt-1">
                  <button
                    onClick={() => {
                      setIsProfileOpen(false);
                      void logout().catch((error: unknown) => {
                        const message = error instanceof Error ? error.message : 'Sign out failed.';
                        alert(message);
                      });
                    }}
                    className="w-full text-left px-4 py-2 text-xs text-rose-600 hover:bg-rose-50 flex items-center gap-2 font-medium"
                  >
                    <LogOut className="w-4 h-4 text-rose-500" />
                    <span>Sign Out</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
};
