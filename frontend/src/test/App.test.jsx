import React from 'react';
import { CssBaseline, ThemeProvider } from '@mui/material';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import App from '../App';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import theme from '../theme/theme';

vi.mock('../services/authService', () => ({
  authService: {
    me: vi.fn().mockRejectedValue(new Error('unauthenticated')),
    login: vi.fn(),
    logout: vi.fn(),
    register: vi.fn(),
    updateProfile: vi.fn(),
    updateSettings: vi.fn(),
    changePassword: vi.fn(),
    forgotPassword: vi.fn(),
    resetPassword: vi.fn(),
  },
}));

vi.mock('../services/dashboardService', () => ({
  dashboardService: {
    overview: vi.fn(),
    analytics: vi.fn(),
    recentActivity: vi.fn(),
  },
}));

vi.mock('../services/resumeService', () => ({
  resumeService: {
    list: vi.fn(),
    get: vi.fn(),
    upload: vi.fn(),
    remove: vi.fn(),
    reprocess: vi.fn(),
  },
}));

vi.mock('../services/analysisService', () => ({
  analysisService: {
    list: vi.fn(),
    get: vi.fn(),
    analyze: vi.fn(),
    remove: vi.fn(),
    downloadPdf: vi.fn(),
  },
}));

vi.mock('../services/recommendationService', () => ({
  recommendationService: {
    list: vi.fn(),
    roadmap: vi.fn(),
    bySkill: vi.fn(),
    generate: vi.fn(),
    updateProgress: vi.fn(),
  },
}));

vi.mock('../services/chatService', () => ({
  chatService: {
    status: vi.fn(),
    history: vi.fn(),
    send: vi.fn(),
    clear: vi.fn(),
  },
}));

import { authService } from '../services/authService';
import { dashboardService } from '../services/dashboardService';
import { resumeService } from '../services/resumeService';
import { analysisService } from '../services/analysisService';
import { recommendationService } from '../services/recommendationService';
import { chatService } from '../services/chatService';

function renderAt(path = '/') {
  window.history.pushState({}, '', path);
  return render(
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <ToastProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}

beforeEach(() => {
  localStorage.clear();
  vi.clearAllMocks();
  authService.me.mockRejectedValue(new Error('unauthenticated'));
});

describe('SkillMatch Frontend', () => {
  it('renders landing page hero headline and CTA', async () => {
    renderAt('/');
    expect(await screen.findByText(/Your Resume\. Your Skills\./i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Analyze My Resume/i })).toBeInTheDocument();
  });

  it('redirects unauthenticated users from protected dashboard to login', async () => {
    renderAt('/dashboard');
    expect(await screen.findByText(/Sign in to Skill/i)).toBeInTheDocument();
  });

  it('validates login form and logs in successfully', async () => {
    const mockUser = {
      id: 1,
      first_name: 'Alice',
      last_name: 'Dev',
      username: 'alice_dev',
      email: 'alice@example.com',
      email_notifications: true,
      learning_preferences: {},
      created_at: '2026-01-01T00:00:00Z',
    };
    authService.login.mockResolvedValue({ access_token: 'tok123', user: mockUser });
    dashboardService.overview.mockResolvedValue({
      total_resumes: 1,
      total_analyses: 0,
      average_score: 0,
      highest_score: 0,
      missing_skills_count: 0,
      recommendations_count: 0,
      completed_recommendations: 0,
      in_progress_recommendations: 0,
      learning_progress_pct: 0,
      next_actions: [],
    });
    dashboardService.analytics.mockResolvedValue({
      score_history: [],
      skills_distribution: [],
      matched_vs_missing: [],
      activity_series: [],
    });
    dashboardService.recentActivity.mockResolvedValue({
      recent_resumes: [],
      recent_analyses: [],
    });

    const user = userEvent.setup();
    renderAt('/login');

    await user.type(screen.getByLabelText(/Email Address/i), 'alice@example.com');
    await user.type(screen.getByLabelText(/^Password/i), 'StrongPass1');
    await user.click(screen.getByRole('button', { name: /Sign In/i }));

    await waitFor(() => {
      expect(screen.getByText(/Welcome back, Alice/i)).toBeInTheDocument();
    });
    expect(authService.login).toHaveBeenCalledWith({
      email: 'alice@example.com',
      password: 'StrongPass1',
      remember_me: false,
    });
  });

  it('renders analysis results, recommendations, and career advisor mode badge', async () => {
    localStorage.setItem('skillmatch_token', 'tok123');
    authService.me.mockResolvedValue({
      id: 1,
      first_name: 'Alice',
      last_name: 'Dev',
      username: 'alice_dev',
      email: 'alice@example.com',
      email_notifications: true,
      learning_preferences: {},
      created_at: '2026-01-01T00:00:00Z',
    });
    analysisService.get.mockResolvedValue({
      id: 42,
      resume_filename: 'alice.pdf',
      created_at: '2026-01-02T00:00:00Z',
      job_description: { job_title: 'Python Backend Engineer', company_name: 'Acme' },
      overall_score: 74.5,
      compatibility_category: 'Moderate Match',
      tfidf_score: 0.7,
      keyword_score: 0.65,
      semantic_score: null,
      semantic_available: false,
      semantic_model: null,
      skill_score: 0.8,
      experience_score: 0.9,
      experience_available: true,
      education_score: null,
      education_available: false,
      weights_used: { tfidf: 0.31, keyword: 0.25, skill: 0.31, experience: 0.13 },
      scoring_note: 'Semantic excluded because unavailable.',
      matched_skills: [{ name: 'Python', category: 'Programming Languages', status: 'Matched', relevance: 'High', in_job_description: true, jd_mentions: 2 }],
      missing_skills: [{ name: 'Docker', category: 'Cloud & DevOps', status: 'Missing', relevance: 'High', in_job_description: true, jd_mentions: 1 }],
      additional_skills: [],
      keyword_details: { keyword_coverage_pct: 65, matched_keywords: [], missing_keywords: [] },
      experience_details: { note: 'Meets requirement', candidate: { full_time_years: 3, internship_years: 0 } },
      education_details: { note: 'Not specified', candidate: {} },
      ats_score: 82,
      ats_feedback: { disclaimer: 'Internal heuristic.', feedback: [] },
      recommendations: [],
    });

    renderAt('/analysis/42');
    expect(await screen.findByText(/Python Backend Engineer/i)).toBeInTheDocument();
    expect(screen.getByText(/74\.5%/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Unavailable/i).length).toBeGreaterThanOrEqual(1);

    // Career advisor shows transparent fallback badge
    chatService.history.mockResolvedValue([]);
    chatService.status.mockResolvedValue({ provider: 'rule_based_fallback', llm_enabled: false });
    renderAt('/advisor');
    expect(await screen.findByText(/Rule-Based Contextual Mode/i)).toBeInTheDocument();

    // Recommendations page renders
    recommendationService.list.mockResolvedValue([]);
    recommendationService.roadmap.mockResolvedValue({ phases: [] });
    resumeService.list.mockResolvedValue([]);
    renderAt('/recommendations');
    expect(await screen.findByText(/Learning Recommendations/i)).toBeInTheDocument();
  });
});
