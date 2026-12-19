import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { AppNotification } from '../types';
import { useAuth } from '../context/AuthContext';
import {
  Bell,
  CheckCircle2,
  XCircle,
  RefreshCw,
  FileCheck2,
  Sparkles,
  Check,
  Trash2,
  Clock,
  ArrowRight
} from 'lucide-react';

interface NotificationsPageProps {
  onNavigateCandidate?: (candidateId: string) => void;
}

export const NotificationsPage: React.FC<NotificationsPageProps> = ({
  onNavigateCandidate,
}) => {
  const { liveRevision } = useAuth();
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [filter, setFilter] = useState<'all' | 'unread' | 'approvals'>('all');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      setIsLoading(true);
      try {
        const list = await api.getNotifications();
        setNotifications(list);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [liveRevision]);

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
    if (notif.candidateId && onNavigateCandidate) {
      onNavigateCandidate(notif.candidateId);
    }
  };

  const filteredNotifs = notifications.filter((n) => {
    if (filter === 'unread') return !n.isRead;
    if (filter === 'approvals') return n.type === 'approval' || n.type === 'rejection';
    return true;
  });

  const unreadCount = notifications.filter((n) => !n.isRead).length;

  return (
    <div className="max-w-4xl mx-auto space-y-5">
      {/* Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Bell className="w-5 h-5 text-blue-600" />
            <h1 className="text-lg font-bold text-slate-900">Notifications & Real-Time Alert Center</h1>
            {unreadCount > 0 && (
              <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-rose-100 text-rose-700">
                {unreadCount} Unread
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Real-time candidate approval updates, resume revision requests, and client requisition assignments
          </p>
        </div>

        <div className="flex items-center gap-2">
          {unreadCount > 0 && (
            <button
              onClick={handleMarkAllRead}
              className="px-3 py-1.5 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 transition flex items-center gap-1.5"
            >
              <Check className="w-3.5 h-3.5 text-blue-600" />
              <span>Mark All as Read</span>
            </button>
          )}
        </div>
      </div>

      {/* Tabs Filter */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2 text-xs">
        <button
          onClick={() => setFilter('all')}
          className={`px-3 py-1.5 rounded-lg font-semibold transition ${
            filter === 'all' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          All Activity ({notifications.length})
        </button>
        <button
          onClick={() => setFilter('unread')}
          className={`px-3 py-1.5 rounded-lg font-semibold transition ${
            filter === 'unread' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          Unread Only ({unreadCount})
        </button>
        <button
          onClick={() => setFilter('approvals')}
          className={`px-3 py-1.5 rounded-lg font-semibold transition ${
            filter === 'approvals' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          Approval & Rejection Decisions
        </button>
      </div>

      {/* Notifications List */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-2xs divide-y divide-slate-100">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-slate-500">
            Loading notifications...
          </div>
        ) : filteredNotifs.length === 0 ? (
          <div className="p-12 text-center text-xs text-slate-500">
            <Bell className="w-8 h-8 text-slate-300 mx-auto mb-2" />
            <p className="font-semibold text-slate-700">No notifications found</p>
            <p className="text-slate-400 mt-0.5">You're all caught up!</p>
          </div>
        ) : (
          filteredNotifs.map((n) => {
            const isApproval = n.type === 'approval';
            const isRejection = n.type === 'rejection';
            const isChanges = n.type === 'changes_requested';

            return (
              <div
                key={n.id}
                onClick={() => handleNotifClick(n)}
                className={`p-4 flex items-start gap-4 hover:bg-slate-50/80 transition cursor-pointer text-xs ${
                  !n.isRead ? 'bg-blue-50/30' : ''
                }`}
              >
                {/* Icon based on notification type */}
                <div className="shrink-0 mt-0.5">
                  {isApproval && (
                    <div className="w-8 h-8 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center">
                      <CheckCircle2 className="w-4 h-4" />
                    </div>
                  )}
                  {isRejection && (
                    <div className="w-8 h-8 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center">
                      <XCircle className="w-4 h-4" />
                    </div>
                  )}
                  {isChanges && (
                    <div className="w-8 h-8 rounded-full bg-purple-100 text-purple-600 flex items-center justify-center">
                      <RefreshCw className="w-4 h-4" />
                    </div>
                  )}
                  {!isApproval && !isRejection && !isChanges && (
                    <div className="w-8 h-8 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center">
                      <Bell className="w-4 h-4" />
                    </div>
                  )}
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <p className={`font-semibold ${!n.isRead ? 'text-blue-950 font-bold' : 'text-slate-900'}`}>
                      {n.title}
                    </p>
                    <span className="font-mono text-[10px] text-slate-400 whitespace-nowrap">
                      {n.timestamp}
                    </span>
                  </div>

                  <p className="text-slate-600 mt-1 leading-relaxed">
                    {n.message}
                  </p>

                  <div className="flex items-center gap-3 mt-2 text-[11px] text-slate-400">
                    <span>Actor: <strong className="text-slate-700">{n.actorName}</strong></span>
                    {n.candidateId && (
                      <span className="text-blue-600 font-semibold hover:underline flex items-center gap-0.5">
                        <span>Open candidate file</span>
                        <ArrowRight className="w-3 h-3" />
                      </span>
                    )}
                  </div>
                </div>

                {!n.isRead && (
                  <span className="w-2.5 h-2.5 rounded-full bg-blue-600 shrink-0 self-center" />
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
