import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../context/AuthContext';
import { AuthLoginType, User, RecruiterMetric } from '../types';
import { api } from '../services/api';
import {
  Users,
  UserPlus,
  Search,
} from 'lucide-react';

export const UserManagementPage: React.FC = () => {
  const { allUsers, currentUser, refreshUsers, liveRevision } = useAuth();
  const [metrics, setMetrics] = useState<RecruiterMetric[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newName, setNewName] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [accountType, setAccountType] = useState<AuthLoginType>('RECRUITER');
  const [isCreating, setIsCreating] = useState(false);
  const [savingUserId, setSavingUserId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    const fetchMetrics = async () => {
      setIsLoading(true);
      try {
        const m = await api.getRecruiterMetrics();
        setMetrics(m);
      } finally {
        setIsLoading(false);
      }
    };
    fetchMetrics();
  }, [liveRevision]);

  // Filter users
  const filteredUsers = useMemo(() => {
    return allUsers.filter((u) => {
      const matchSearch =
        u.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.employeeId.toLowerCase().includes(searchQuery.toLowerCase()) ||
        u.department.toLowerCase().includes(searchQuery.toLowerCase());

      const matchRole = roleFilter === 'ALL' || u.role === roleFilter;

      return matchSearch && matchRole;
    });
  }, [allUsers, searchQuery, roleFilter]);

  const recruiterCount = allUsers.filter((u) => u.role === 'recruiter').length;
  const activeRecruiterCount = allUsers.filter((u) => u.role === 'recruiter' && u.status === 'Active').length;

  const handleCreateAccount = async (event: React.FormEvent) => {
    event.preventDefault();
    setIsCreating(true);
    setErrorMessage('');
    try {
      await api.createAccount(newName.trim(), newEmail.trim(), newPassword, accountType);
      await Promise.all([refreshUsers(), api.getRecruiterMetrics().then(setMetrics)]);
      setShowCreateForm(false);
      setNewName('');
      setNewEmail('');
      setNewPassword('');
      setAccountType('RECRUITER');
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Unable to create account.');
    } finally {
      setIsCreating(false);
    }
  };

  const handleStatusChange = async (user: User) => {
    const isActive = user.status !== 'Active';
    const action = isActive ? 'activate' : 'deactivate';
    if (!window.confirm(`Are you sure you want to ${action} ${user.name}?`)) return;
    setSavingUserId(user.id);
    setErrorMessage('');
    try {
      await api.updateUserStatus(user.id, isActive);
      await Promise.all([refreshUsers(), api.getRecruiterMetrics().then(setMetrics)]);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : `Unable to ${action} user.`);
    } finally {
      setSavingUserId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-2xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Users className="w-5 h-5 text-blue-600" />
            <h1 className="text-lg font-bold text-slate-900">User & Recruiter Management</h1>
            <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
              {activeRecruiterCount} Active Recruiters
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Create Admin and Recruiter accounts, and manage recruiter access.
          </p>
        </div>

        {currentUser?.role === 'super_admin' && (
          <button
            onClick={() => setShowCreateForm((open) => !open)}
            className="px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-2xs transition flex items-center gap-1.5"
          >
            <UserPlus className="w-4 h-4" />
            <span>Create Account</span>
          </button>
        )}
      </div>

      {errorMessage && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700" role="alert">
          {errorMessage}
        </div>
      )}

      {showCreateForm && (
        <form onSubmit={handleCreateAccount} className="bg-white p-5 rounded-xl border border-slate-200 shadow-2xs grid gap-3 sm:grid-cols-5">
          <select
            aria-label="Account type"
            value={accountType}
            onChange={(event) => setAccountType(event.target.value === 'ADMIN' ? 'ADMIN' : 'RECRUITER')}
            className="p-2 rounded-lg border border-slate-300 text-xs"
          >
            <option value="RECRUITER">Recruiter account</option>
            <option value="ADMIN">Admin account</option>
          </select>
          <input
            value={newName}
            onChange={(event) => setNewName(event.target.value)}
            placeholder="Full name"
            className="p-2 rounded-lg border border-slate-300 text-xs"
            required
          />
          <input
            type="email"
            value={newEmail}
            onChange={(event) => setNewEmail(event.target.value)}
            placeholder="Work email"
            className="p-2 rounded-lg border border-slate-300 text-xs"
            required
          />
          <input
            type="password"
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            placeholder="Temporary password"
            className="p-2 rounded-lg border border-slate-300 text-xs"
            required
          />
          <button
            type="submit"
            disabled={isCreating}
            className="rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"
          >
            {isCreating ? 'Creating…' : `Create ${accountType === 'ADMIN' ? 'Admin' : 'Recruiter'}`}
          </button>
        </form>
      )}

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs flex flex-col sm:flex-row items-center justify-between gap-3 text-xs">
        <div className="relative w-full sm:w-72">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search name, ID, department..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-8 pr-3 py-2 rounded-lg border border-slate-300 text-slate-900 bg-white focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs"
          />
        </div>

        <div className="flex items-center gap-2 w-full sm:w-auto">
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="py-2 px-3 rounded-lg border border-slate-300 text-slate-800 bg-white font-medium focus:outline-hidden focus:ring-1 focus:ring-blue-500 text-xs"
          >
            <option value="ALL">All Accounts ({allUsers.length})</option>
            <option value="super_admin">Admins ({allUsers.filter((user) => user.role === 'super_admin').length})</option>
            <option value="recruiter">Recruiters ({recruiterCount})</option>
          </select>
        </div>
      </div>

      {/* Users & 20 Recruiters Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100/80 border-b border-slate-200 text-slate-600 font-semibold uppercase text-[11px] tracking-wider">
                <th className="py-3 px-4">User / Recruiter</th>
                <th className="py-3 px-4">Role & Access</th>
                <th className="py-3 px-4">Employee ID</th>
                <th className="py-3 px-4">Department / Desk</th>
                <th className="py-3 px-4">Location</th>
                <th className="py-3 px-4">Total Submissions</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {isLoading ? (
                <tr>
                  <td colSpan={8} className="py-8 px-4 text-center text-slate-500">
                    Loading users…
                  </td>
                </tr>
              ) : filteredUsers.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 px-4 text-center text-slate-500">
                    No users found.
                  </td>
                </tr>
              ) : filteredUsers.map((user) => {
                const metric = metrics.find((m) => m.recruiterId === user.id);
                const isAdmin = user.role === 'super_admin';

                return (
                  <tr key={user.id} className="hover:bg-slate-50 transition">
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-3">
                        <div
                          className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs ${
                            isAdmin ? 'bg-purple-100 text-purple-700' : 'bg-blue-100 text-blue-700'
                          }`}
                        >
                          {user.initials}
                        </div>
                        <div>
                          <div className="font-semibold text-slate-900">{user.name}</div>
                          <div className="text-[11px] text-slate-400">{user.email}</div>
                        </div>
                      </div>
                    </td>

                    <td className="py-3.5 px-4 whitespace-nowrap">
                      {isAdmin && (
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-purple-50 text-purple-700 border border-purple-200">
                          Admin
                        </span>
                      )}
                      {!isAdmin && (
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-blue-50 text-blue-700 border border-blue-200">
                          Recruiter
                        </span>
                      )}
                    </td>

                    <td className="py-3.5 px-4 font-mono font-semibold text-slate-600 whitespace-nowrap">
                      {user.employeeId}
                    </td>

                    <td className="py-3.5 px-4">
                      <div className="font-medium text-slate-800">{user.department}</div>
                      <div className="text-[10px] text-slate-400">{user.designation}</div>
                    </td>

                    <td className="py-3.5 px-4 whitespace-nowrap text-slate-600">
                      {user.location || 'India IT Hub'}
                    </td>

                    <td className="py-3.5 px-4 whitespace-nowrap font-semibold text-slate-900">
                      {metric ? `${metric.totalSubmissions} submissions` : 'N/A (Admin)'}
                    </td>

                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                        <span className={`w-1.5 h-1.5 rounded-full ${user.status === 'Active' ? 'bg-emerald-600' : 'bg-slate-400'}`} />
                        {user.status}
                      </span>
                    </td>

                    <td className="py-3.5 px-4 text-right whitespace-nowrap">
                      {user.role === 'recruiter' ? (
                        <button
                          onClick={() => void handleStatusChange(user)}
                          disabled={savingUserId === user.id}
                          className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 text-[11px] font-medium"
                        >
                          {savingUserId === user.id ? 'Saving…' : user.status === 'Active' ? 'Deactivate' : 'Activate'}
                        </button>
                      ) : (
                        <span className="text-[11px] text-slate-400">Admin account</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
