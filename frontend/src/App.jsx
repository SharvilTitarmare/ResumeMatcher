import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import AppLayout from './components/common/AppLayout';
import ProtectedRoute from './components/common/ProtectedRoute';
import AIInsightsPage from './pages/AIInsightsPage';
import AnalysisPage from './pages/AnalysisPage';
import AnalysisResultPage from './pages/AnalysisResultPage';
import CareerAdvisorPage from './pages/CareerAdvisorPage';
import CareerRecommendationsPage from './pages/CareerRecommendationsPage';
import DashboardPage from './pages/DashboardPage';
import ESCOExplorerPage from './pages/ESCOExplorerPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import MySkillsPage from './pages/MySkillsPage';
import OnboardingPage from './pages/OnboardingPage';
import ProfilePage from './pages/ProfilePage';
import RecommendationsPage from './pages/RecommendationsPage';
import RegisterPage from './pages/RegisterPage';
import ResetPasswordPage from './pages/ResetPasswordPage';
import ResumePage from './pages/ResumePage';
import SavedOccupationsPage from './pages/SavedOccupationsPage';
import SettingsPage from './pages/SettingsPage';

function ProtectedPage({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />

        <Route path="/onboarding" element={<ProtectedRoute><OnboardingPage /></ProtectedRoute>} />
        <Route path="/dashboard" element={<ProtectedPage><DashboardPage /></ProtectedPage>} />
        <Route path="/resumes" element={<ProtectedPage><ResumePage /></ProtectedPage>} />
        <Route path="/insights" element={<ProtectedPage><AIInsightsPage /></ProtectedPage>} />
        <Route path="/skills" element={<ProtectedPage><MySkillsPage /></ProtectedPage>} />
        <Route path="/career" element={<ProtectedPage><CareerRecommendationsPage /></ProtectedPage>} />
        <Route path="/saved-occupations" element={<ProtectedPage><SavedOccupationsPage /></ProtectedPage>} />
        <Route path="/esco" element={<ProtectedPage><ESCOExplorerPage /></ProtectedPage>} />
        <Route path="/analysis" element={<ProtectedPage><AnalysisPage /></ProtectedPage>} />
        <Route path="/analysis/:id" element={<ProtectedPage><AnalysisResultPage /></ProtectedPage>} />
        <Route path="/recommendations" element={<ProtectedPage><RecommendationsPage /></ProtectedPage>} />
        <Route path="/advisor" element={<ProtectedPage><CareerAdvisorPage /></ProtectedPage>} />
        <Route path="/profile" element={<ProtectedPage><ProfilePage /></ProtectedPage>} />
        <Route path="/settings" element={<ProtectedPage><SettingsPage /></ProtectedPage>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
