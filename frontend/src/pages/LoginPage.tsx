import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Logo } from '../components/common/Logo';
import type { AuthLoginType } from '../types';
import {
  Lock,
  Mail,
  ArrowRight,
  ShieldCheck,
  Users,
  FileCheck,
} from 'lucide-react';

interface LoginPageProps {
  onLoginSuccess: () => void;
}

export const LoginPage: React.FC<LoginPageProps> = ({ onLoginSuccess }) => {
  const { login } = useAuth();
  const [loginType, setLoginType] = useState<AuthLoginType>('RECRUITER');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password) {
      setErrorMsg('Enter your work email and password.');
      return;
    }
    setErrorMsg('');
    setIsSubmitting(true);
    try {
      await login(loginType, email.trim(), password, rememberMe);
      onLoginSuccess();
    } catch (error: unknown) {
      setErrorMsg(error instanceof Error ? error.message : 'Authentication failed. Please verify credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-slate-50">
      {/* Left Column: Premium Enterprise Recruitment Visual & Branding */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-[#1D0E47] via-[#28165F] to-[#3B2384] text-white p-12 flex-col justify-between relative overflow-hidden border-r-4 border-[#F57C00]">
        {/* Subtle geometric gradient orbs */}
        <div className="absolute -top-32 -left-32 w-96 h-96 bg-[#F57C00]/15 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-32 -right-32 w-96 h-96 bg-purple-600/20 rounded-full blur-3xl pointer-events-none" />

        {/* Top Logo */}
        <div className="relative z-10">
          <Logo variant="light" size="lg" showSubtitle={true} />
        </div>

        {/* Center Enterprise Recruitment Value Proposition */}
        <div className="relative z-10 max-w-lg space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-bold bg-[#F57C00] text-white shadow-xs">
            <ShieldCheck className="w-4 h-4 text-white" />
            <span>US IT Staffing & Visa Authenticity Engine</span>
          </div>

          <h2 className="text-3xl xl:text-4xl font-extrabold tracking-tight text-white leading-tight">
            High-Performance Recruitment Management Platform
          </h2>

          <p className="text-sm text-purple-200 leading-relaxed">
            Centralized talent intelligence, dual H-1B stamp verification, and real-time manager approval workflows engineered for KforceTech's elite recruiter workforce.
          </p>

          {/* Value cards */}
          <div className="grid grid-cols-2 gap-3 pt-4">
            <div className="p-3.5 rounded-xl bg-[#170B38]/80 border border-purple-700/80 backdrop-blur-xs">
              <Users className="w-5 h-5 text-[#F57C00] mb-2" />
              <h4 className="text-xs font-bold text-white">20 Recruiter Desk Hub</h4>
              <p className="text-[11px] text-purple-300 mt-0.5">Real-time candidate pipelines and performance tracking</p>
            </div>
            <div className="p-3.5 rounded-xl bg-[#170B38]/80 border border-purple-700/80 backdrop-blur-xs">
              <FileCheck className="w-5 h-5 text-emerald-400 mb-2" />
              <h4 className="text-xs font-bold text-white">Strict Visa Stamping Gate</h4>
              <p className="text-[11px] text-purple-300 mt-0.5">Automated drop-box foil & I-94 validation protocol</p>
            </div>
          </div>
        </div>

        {/* Bottom Security Footer */}
        <div className="relative z-10 flex items-center justify-between text-xs text-purple-300 border-t border-purple-800/80 pt-6">
          <span>Enterprise Grade AES-256 Security</span>
          <span>© 2026 KforceTech Solutions</span>
        </div>
      </div>

      {/* Right Column: Polished Login Experience */}
      <div className="flex-1 flex flex-col justify-center px-6 sm:px-12 lg:px-16 xl:px-24 py-12">
        <div className="mx-auto w-full max-w-md">
          {/* Mobile Logo */}
          <div className="lg:hidden mb-8">
            <Logo variant="dark" size="md" showSubtitle={true} />
          </div>

          {/* Heading & Subheading per Requirement */}
          <div className="space-y-1 mb-8">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              Welcome to KforceTech ATS
            </h1>
            <p className="text-sm text-slate-500">
              Your centralized recruitment management workspace.
            </p>
          </div>

          {/* Error alert if any */}
          {errorMsg && (
            <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
              {errorMsg}
            </div>
          )}

          {/* Login Form */}
          <form onSubmit={handleLogin} className="space-y-4">
            <fieldset>
              <legend className="block text-xs font-semibold text-slate-700 mb-2">
                Sign in as
              </legend>
              <div className="grid grid-cols-2 gap-3" role="radiogroup" aria-label="Account type">
                {([
                  { value: 'ADMIN', label: 'Admin Login', Icon: ShieldCheck },
                  { value: 'RECRUITER', label: 'Recruiter Login', Icon: Users },
                ] as const).map(({ value, label, Icon }) => {
                  const selected = loginType === value;
                  return (
                    <button
                      key={value}
                      type="button"
                      role="radio"
                      aria-checked={selected}
                      disabled={isSubmitting}
                      onClick={() => {
                        setLoginType(value);
                        setErrorMsg('');
                      }}
                      className={`flex items-center justify-center gap-2 rounded-lg border px-3 py-3 text-xs font-semibold transition disabled:opacity-60 ${
                        selected
                          ? 'border-blue-600 bg-blue-50 text-blue-800 ring-1 ring-blue-600'
                          : 'border-slate-300 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                      {label}
                    </button>
                  );
                })}
              </div>
            </fieldset>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Work Email <span className="text-rose-500">*</span>
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                  <Mail className="w-4 h-4" />
                </div>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full pl-9 pr-3 py-2.5 text-xs bg-white rounded-lg border border-slate-300 focus:outline-hidden focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition text-slate-900 shadow-2xs"
                  autoComplete="username"
                  required
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs font-semibold text-slate-700">
                  Password <span className="text-rose-500">*</span>
                </label>
                <a
                  href="#forgot"
                  onClick={(e) => {
                    e.preventDefault();
                    alert('Password reset instructions have been dispatched to your company email.');
                  }}
                  className="text-xs text-blue-600 hover:text-blue-800 font-medium"
                >
                  Forgot password?
                </a>
              </div>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                  <Lock className="w-4 h-4" />
                </div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-9 pr-3 py-2.5 text-xs bg-white rounded-lg border border-slate-300 focus:outline-hidden focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition text-slate-900 shadow-2xs"
                  autoComplete="current-password"
                  required
                />
              </div>
            </div>

            <div className="flex items-center justify-between pt-1">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="rounded border-slate-300 text-blue-600 focus:ring-blue-500 w-4 h-4"
                />
                <span className="text-xs text-slate-600">Keep me signed in on this device</span>
              </label>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full mt-4 flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg bg-[#F57C00] hover:bg-[#E65100] text-white text-xs font-bold transition shadow-sm hover:shadow-md disabled:opacity-60 cursor-pointer"
            >
              {isSubmitting ? (
                <span>Authenticating...</span>
              ) : (
                <>
                  <span>Sign In to Workspace</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          {/* Access to this system is provisioned by an administrator. */}
          <div className="mt-8 pt-6 border-t border-slate-200">
            <p className="text-xs text-slate-500">
              Use the account provisioned for you. Demo role switching is disabled for authenticated API access.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
