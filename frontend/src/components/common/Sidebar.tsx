import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { Logo } from './Logo';
import {
  LayoutDashboard,
  UserPlus,
  Users,
  Clock,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Bell,
  UserCheck,
  FileSearch,
  History,
  ShieldAlert,
  BarChart3,
  FileSpreadsheet,
  Settings,
  ClipboardList,
  ChevronRight,
  LogOut,
  FolderOpen
} from 'lucide-react';

export type NavItemKey =
  | 'dashboard'
  | 'add-candidate'
  | 'my-candidates'
  | 'all-candidates'
  | 'pending-approvals'
  | 'approved'
  | 'rejected'
  | 'changes-requested'
  | 'all-recruiters'
  | 'resume-review'
  | 'approval-history'
  | 'duplicate-alerts'
  | 'analytics'
  | 'reports'
  | 'user-management'
  | 'audit-logs'
  | 'system-settings'
  | 'recruiter-activity'
  | 'notifications'
  | 'my-profile';

interface NavItemDef {
  key: NavItemKey;
  label: string;
  icon: any;
  badge?: string;
  badgeColor?: string;
  highlight?: boolean;
}

interface SidebarProps {
  currentTab: NavItemKey;
  onSelectTab: (tab: NavItemKey) => void;
  isOpen: boolean;
  onClose: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  onSelectTab,
  isOpen,
  onClose,
}) => {
  const { currentUser, logout } = useAuth();

  if (!currentUser) return null;

  const role = currentUser.role;

  // Build role-specific navigation list
  const getNavItems = (): NavItemDef[] => {
    if (role === 'super_admin') {
      return [
        { key: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { key: 'all-recruiters', label: 'All Recruiters (20)', icon: Users, badge: '20' },
        { key: 'all-candidates', label: 'All Candidates', icon: FolderOpen },
        { key: 'pending-approvals', label: 'Pending Approvals', icon: Clock, badge: 'Queue', badgeColor: 'bg-amber-500/20 text-amber-300' },
        { key: 'resume-review', label: 'Resume Review Workspace', icon: FileSearch, badge: 'Pro', badgeColor: 'bg-blue-500/30 text-blue-300' },
        { key: 'approval-history', label: 'Approval History', icon: History },
        { key: 'duplicate-alerts', label: 'Duplicate Alerts', icon: ShieldAlert, badge: '2', badgeColor: 'bg-rose-500/20 text-rose-300' },
        { key: 'analytics', label: 'Analytics & Insights', icon: BarChart3 },
        { key: 'reports', label: 'Export Reports (XLSX)', icon: FileSpreadsheet },
        { key: 'user-management', label: 'User Management', icon: UserCheck },
        { key: 'audit-logs', label: 'System Audit Logs', icon: ClipboardList },
        { key: 'system-settings', label: 'System Settings', icon: Settings },
      ];
    }

    if (role === 'manager') {
      return [
        { key: 'dashboard', label: 'Management Dashboard', icon: LayoutDashboard },
        { key: 'resume-review', label: 'Candidate Review', icon: FileSearch, badge: 'Active', badgeColor: 'bg-blue-500/30 text-blue-300' },
        { key: 'all-candidates', label: 'All Permitted Candidates', icon: FolderOpen },
        { key: 'recruiter-activity', label: 'Recruiter Activity', icon: Users },
        { key: 'approval-history', label: 'Decision History', icon: History },
        { key: 'reports', label: 'Reports & Exports', icon: FileSpreadsheet },
        { key: 'notifications', label: 'Notifications', icon: Bell },
        { key: 'my-profile', label: 'My Profile', icon: UserCheck },
      ];
    }

    // Default: Recruiter Sidebar
    return [
      { key: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
      { key: 'add-candidate', label: '+ Add New Candidate', icon: UserPlus, highlight: true },
      { key: 'my-candidates', label: 'My Candidates', icon: FolderOpen },
      { key: 'pending-approvals', label: 'Pending Approval', icon: Clock, badge: '4', badgeColor: 'bg-amber-500/20 text-amber-300' },
      { key: 'approved', label: 'Approved Candidates', icon: CheckCircle2, badge: '29', badgeColor: 'bg-emerald-500/20 text-emerald-300' },
      { key: 'rejected', label: 'Rejected Submissions', icon: XCircle },
      { key: 'changes-requested', label: 'Changes Requested', icon: RefreshCw, badge: '2', badgeColor: 'bg-purple-500/20 text-purple-300' },
      { key: 'notifications', label: 'Notifications', icon: Bell },
      { key: 'my-profile', label: 'My Profile', icon: UserCheck },
    ];
  };

  const navItems = getNavItems();

  const handleSelect = (key: string) => {
    onSelectTab(key as NavItemKey);
    onClose();
  };

  return (
    <>
      {/* Mobile Backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-40 lg:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar container with Official KforceTech Violet (#1D0E47) theme */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-72 bg-[#1D0E47] text-purple-100 flex flex-col border-r border-[#28165F] transition-transform duration-200 ease-in-out lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Sidebar Header with KforceTech Logo */}
        <div className="h-16 flex items-center px-6 border-b border-[#28165F] bg-[#170B38]">
          <Logo variant="light" size="sm" showSubtitle={true} />
        </div>

        {/* Current User Role Header Badge */}
        <div className="px-6 py-3.5 bg-[#251259]/60 border-b border-[#28165F] flex items-center justify-between">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-[#F57C00] text-white flex items-center justify-center text-xs font-bold shadow-xs">
              {currentUser.initials}
            </div>
            <div className="min-w-0">
              <p className="text-xs font-bold text-white truncate">{currentUser.name}</p>
              <p className="text-[10px] text-purple-300 truncate">
                {role === 'super_admin' ? 'Admin' : role === 'manager' ? 'Delivery Manager' : 'Recruiter'}
              </p>
            </div>
          </div>
          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#170B38] text-purple-200 border border-purple-800">
            {currentUser.employeeId}
          </span>
        </div>

        {/* Navigation items list */}
        <div className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          <div className="px-3 pb-2 text-[10px] font-extrabold uppercase tracking-wider text-purple-400">
            {role === 'super_admin' ? 'Admin Control Center' : role === 'manager' ? 'Management Workspace' : 'Recruitment Workspace'}
          </div>

          {navItems.map((item) => {
            const isActive = currentTab === item.key;
            const Icon = item.icon;

            return (
              <button
                key={item.key}
                onClick={() => handleSelect(item.key)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-medium transition-all ${
                  item.highlight
                    ? 'bg-[#F57C00] text-white hover:bg-[#E65100] shadow-sm my-1.5 font-bold'
                    : isActive
                    ? 'bg-[#3B2384] text-white font-bold border-l-3 border-[#F57C00] pl-2.5 shadow-xs'
                    : 'text-purple-200 hover:text-white hover:bg-[#251259]'
                }`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <Icon
                    className={`w-4 h-4 shrink-0 ${
                      item.highlight
                        ? 'text-white'
                        : isActive
                        ? 'text-[#F57C00]'
                        : 'text-purple-300'
                    }`}
                  />
                  <span className="truncate">{item.label}</span>
                </div>

                <div className="flex items-center gap-1.5">
                  {item.badge && (
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                        item.badgeColor || 'bg-purple-900/60 text-purple-200'
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                  {isActive && !item.highlight && (
                    <ChevronRight className="w-3.5 h-3.5 text-[#F57C00] shrink-0" />
                  )}
                </div>
              </button>
            );
          })}
        </div>

        {/* Sidebar Footer with Sign Out */}
        <div className="p-3 border-t border-[#28165F] bg-[#170B38]">
          <button
            onClick={logout}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs text-purple-300 hover:text-rose-400 hover:bg-rose-500/10 transition"
          >
            <LogOut className="w-4 h-4" />
            <span>Sign Out Session</span>
          </button>
        </div>
      </aside>
    </>
  );
};
