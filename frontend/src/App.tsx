import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Header } from './components/common/Header';
import { Sidebar, NavItemKey } from './components/common/Sidebar';
import { LoginPage } from './pages/LoginPage';
import { RecruiterDashboard } from './pages/RecruiterDashboard';
import { SuperAdminDashboard } from './pages/SuperAdminDashboard';
import { ManagerDashboard } from './pages/ManagerDashboard';
import { CandidateDirectory } from './pages/CandidateDirectory';
import { AddCandidatePage } from './pages/AddCandidatePage';
import { ResumeReviewPage } from './pages/ResumeReviewPage';
import { ApprovalHistoryPage } from './pages/ApprovalHistoryPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { UserManagementPage } from './pages/UserManagementPage';
import { DuplicateAlertsPage } from './pages/DuplicateAlertsPage';
import { ReportsPage } from './pages/ReportsPage';
import { ProfileSettingsPage } from './pages/ProfileSettingsPage';

const MainLayout: React.FC = () => {
  const { currentUser, isLoading } = useAuth();
  const [currentTab, setCurrentTab] = useState<NavItemKey>('dashboard');
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [reviewCandidateId, setReviewCandidateId] = useState<string | undefined>(undefined);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900 text-white text-xs">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-3 border-blue-500 border-t-transparent rounded-full animate-spin" />
          <p className="font-semibold tracking-wider text-slate-300">LOADING KFORCETECH ATS...</p>
        </div>
      </div>
    );
  }

  // If user is not logged in, render Login Page
  if (!currentUser) {
    return (
      <LoginPage
        onLoginSuccess={() => {
          setCurrentTab('dashboard');
        }}
      />
    );
  }

  // Navigation handlers
  const handleOpenResumeReview = (candidateId?: string) => {
    setReviewCandidateId(candidateId);
    setCurrentTab('resume-review');
  };

  const renderContent = () => {
    switch (currentTab) {
      case 'dashboard':
        if (currentUser.role === 'super_admin') {
          return (
            <SuperAdminDashboard
              onNavigateResumeReview={handleOpenResumeReview}
              onNavigateCandidateDirectory={() => setCurrentTab('all-candidates')}
              onNavigateUserManagement={() => setCurrentTab('user-management')}
              onNavigateApprovalHistory={() => setCurrentTab('approval-history')}
            />
          );
        }
        if (currentUser.role === 'manager') {
          return (
            <ManagerDashboard
              onNavigateResumeReview={handleOpenResumeReview}
              onNavigateCandidateDirectory={() => setCurrentTab('all-candidates')}
              onNavigateApprovalHistory={() => setCurrentTab('approval-history')}
            />
          );
        }
        return (
          <RecruiterDashboard
            onNavigateAddCandidate={() => setCurrentTab('add-candidate')}
            onNavigateCandidateDirectory={() => setCurrentTab('my-candidates')}
            onNavigateNotifications={() => setCurrentTab('notifications')}
          />
        );

      case 'add-candidate':
        return (
          <AddCandidatePage
            onBack={() => setCurrentTab('dashboard')}
            onSuccess={() => setCurrentTab('my-candidates')}
          />
        );

      case 'my-candidates':
      case 'all-candidates':
      case 'pending-approvals':
      case 'approved':
      case 'rejected':
      case 'changes-requested':
        return (
          <CandidateDirectory
            onNavigateResumeReview={handleOpenResumeReview}
            onNavigateAddCandidate={() => setCurrentTab('add-candidate')}
          />
        );

      case 'resume-review':
        return (
          <ResumeReviewPage
            initialCandidateId={reviewCandidateId}
            onBack={() => setCurrentTab('dashboard')}
            onDecisionSuccess={() => setCurrentTab('approval-history')}
          />
        );

      case 'approval-history':
      case 'audit-logs':
        return <ApprovalHistoryPage />;

      case 'notifications':
        return (
          <NotificationsPage
            onNavigateCandidate={(id) => handleOpenResumeReview(id)}
          />
        );

      case 'all-recruiters':
      case 'recruiter-activity':
      case 'user-management':
        return <UserManagementPage />;

      case 'duplicate-alerts':
        return <DuplicateAlertsPage />;

      case 'reports':
        return <ReportsPage />;

      case 'my-profile':
      case 'system-settings':
        return <ProfileSettingsPage />;

      case 'analytics':
        return (
          <SuperAdminDashboard
            onNavigateResumeReview={handleOpenResumeReview}
            onNavigateCandidateDirectory={() => setCurrentTab('all-candidates')}
            onNavigateUserManagement={() => setCurrentTab('user-management')}
            onNavigateApprovalHistory={() => setCurrentTab('approval-history')}
          />
        );

      default:
        return (
          <RecruiterDashboard
            onNavigateAddCandidate={() => setCurrentTab('add-candidate')}
            onNavigateCandidateDirectory={() => setCurrentTab('my-candidates')}
            onNavigateNotifications={() => setCurrentTab('notifications')}
          />
        );
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex flex-col">
      {/* Sidebar Navigation */}
      <Sidebar
        currentTab={currentTab}
        onSelectTab={(tab) => {
          setCurrentTab(tab);
          setReviewCandidateId(undefined);
        }}
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
      />

      {/* Main Content Area (Offset for lg fixed sidebar) */}
      <div className="lg:pl-72 flex-1 flex flex-col min-w-0">
        {/* Dynamic Header */}
        <Header
          onToggleSidebar={() => setIsSidebarOpen(!isSidebarOpen)}
          onNavigateCandidate={(candId) => handleOpenResumeReview(candId)}
          onNavigateNotifications={() => setCurrentTab('notifications')}
        />

        {/* Page Content Body */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {renderContent()}
        </main>
      </div>
    </div>
  );
};

export function App() {
  return (
    <AuthProvider>
      <MainLayout />
    </AuthProvider>
  );
}

export default App;
