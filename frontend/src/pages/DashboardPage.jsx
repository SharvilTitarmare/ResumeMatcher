import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Grid,
  LinearProgress,
  Stack,
  Typography,
} from '@mui/material';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut, Line } from 'react-chartjs-2';
import {
  AlertCircle,
  ArrowRight,
  Award,
  BookOpen,
  BrainCircuit,
  FileText,
  ScanSearch,
  TrendingUp,
  UploadCloud,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../services/api';
import { dashboardService } from '../services/dashboardService';
import { getScoreColor } from '../components/common/ScoreCircle';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Filler,
  Tooltip,
  Legend
);

const STAT_CARDS = [
  { key: 'total_resumes', label: 'Uploaded Resumes', icon: FileText, color: '#4338CA', bg: '#EEF2FF' },
  { key: 'total_analyses', label: 'Job Analyses', icon: ScanSearch, color: '#7C3AED', bg: '#F5F3FF' },
  { key: 'average_score', label: 'Average Match Score', icon: TrendingUp, color: '#0284C7', bg: '#E0F2FE', suffix: '%' },
  { key: 'highest_score', label: 'Highest Match Score', icon: Award, color: '#059669', bg: '#D1FAE5', suffix: '%' },
  { key: 'missing_skills_count', label: 'Missing Skills', icon: AlertCircle, color: '#D97706', bg: '#FEF3C7' },
  { key: 'recommendations_count', label: 'Recommendations', icon: BookOpen, color: '#4F46E5', bg: '#E0E7FF' },
];

const CHART_PALETTE = ['#4338CA', '#7C3AED', '#0284C7', '#059669', '#D97706', '#DC2626', '#EC4899', '#14B8A6'];

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [activity, setActivity] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const [ov, an, ac] = await Promise.all([
          dashboardService.overview(),
          dashboardService.analytics(),
          dashboardService.recentActivity(),
        ]);
        if (!active) return;
        setOverview(ov);
        setAnalytics(an);
        setActivity(ac);
      } catch (err) {
        if (active) setError(extractErrorMessage(err, 'Failed to load dashboard data.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => { active = false; };
  }, []);

  if (loading) {
    return (
      <Box sx={{ py: 12, textAlign: 'center' }}>
        <CircularProgress />
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          Loading your dashboard...
        </Typography>
      </Box>
    );
  }

  const scoreHistoryData = {
    labels: (analytics?.score_history || []).map((d) => d.label),
    datasets: [
      {
        label: 'Match Score (%)',
        data: (analytics?.score_history || []).map((d) => d.overall_score),
        borderColor: '#4338CA',
        backgroundColor: 'rgba(67, 56, 202, 0.12)',
        tension: 0.35,
        fill: true,
        pointRadius: 4,
      },
      {
        label: 'ATS Heuristic',
        data: (analytics?.score_history || []).map((d) => d.ats_score),
        borderColor: '#7C3AED',
        backgroundColor: 'transparent',
        borderDash: [5, 5],
        tension: 0.35,
        pointRadius: 3,
      },
    ],
  };

  const skillsDistData = {
    labels: (analytics?.skills_distribution || []).map((d) => d.category),
    datasets: [
      {
        data: (analytics?.skills_distribution || []).map((d) => d.count),
        backgroundColor: CHART_PALETTE,
        borderWidth: 2,
        borderColor: '#FFFFFF',
      },
    ],
  };

  const matchedMissingData = {
    labels: (analytics?.matched_vs_missing || []).map((d) => d.label),
    datasets: [
      {
        label: 'Matched',
        data: (analytics?.matched_vs_missing || []).map((d) => d.matched),
        backgroundColor: '#059669',
        borderRadius: 6,
      },
      {
        label: 'Missing',
        data: (analytics?.matched_vs_missing || []).map((d) => d.missing),
        backgroundColor: '#EF4444',
        borderRadius: 6,
      },
    ],
  };

  const activityData = {
    labels: (analytics?.activity_series || []).map((d) => d.date),
    datasets: [
      {
        label: 'Analyses Run',
        data: (analytics?.activity_series || []).map((d) => d.count),
        backgroundColor: '#6366F1',
        borderRadius: 6,
      },
    ],
  };

  const hasAnalyses = (analytics?.score_history?.length || 0) > 0;
  const hasSkills = (analytics?.skills_distribution?.length || 0) > 0;

  return (
    <Box>
      {/* Header & Quick Actions */}
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        justifyContent="space-between"
        alignItems={{ xs: 'flex-start', sm: 'center' }}
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Box>
          <Typography variant="h4" fontWeight={800}>
            Welcome back, {user?.first_name || user?.username}
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Track your real resume compatibility scores, skill gaps, and learning progress.
          </Typography>
        </Box>
        <Stack direction="row" spacing={1.25} flexWrap="wrap" useFlexGap>
          <Button variant="outlined" startIcon={<BrainCircuit size={17} />} onClick={() => navigate('/insights')}>
            AI Insights
          </Button>
          <Button variant="outlined" startIcon={<UploadCloud size={17} />} onClick={() => navigate('/resumes')}>
            Upload Resume
          </Button>
          <Button variant="contained" startIcon={<ScanSearch size={17} />} onClick={() => navigate('/analysis')}>
            New Analysis
          </Button>
        </Stack>
      </Stack>

      {error && <Alert severity="error" sx={{ mb: 3 }}>{error}</Alert>}

      {/* Stat Cards */}
      <Grid container spacing={2.25} sx={{ mb: 3 }}>
        {STAT_CARDS.map(({ key, label, icon: Icon, color, bg, suffix = '' }) => (
          <Grid item xs={12} sm={6} lg={4} xl={2} key={key}>
            <Card sx={{ height: '100%' }}>
              <CardContent sx={{ p: 2.25 }}>
                <Stack direction="row" justifyContent="space-between" alignItems="flex-start">
                  <Box>
                    <Typography variant="caption" color="text.secondary" fontWeight={600}>
                      {label}
                    </Typography>
                    <Typography variant="h4" fontWeight={800} sx={{ mt: 0.75, color: 'text.primary' }}>
                      {overview ? `${overview[key] ?? 0}${suffix}` : `0${suffix}`}
                    </Typography>
                  </Box>
                  <Box sx={{ width: 38, height: 38, borderRadius: 2.5, bgcolor: bg, color, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <Icon size={19} />
                  </Box>
                </Stack>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Learning Progress & Next Actions */}
      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>Skill Development Progress</Typography>
            <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.75 }}>
              <Typography variant="body2" color="text.secondary">
                {overview?.completed_recommendations || 0} completed · {overview?.in_progress_recommendations || 0} in progress
              </Typography>
              <Typography variant="body2" fontWeight={700} color="primary.main">
                {overview?.learning_progress_pct || 0}%
              </Typography>
            </Stack>
            <LinearProgress
              variant="determinate"
              value={overview?.learning_progress_pct || 0}
              sx={{ height: 10, borderRadius: 5, bgcolor: '#E2E8F0', mb: 2 }}
            />
            <Typography variant="body2" color="text.secondary">
              {overview?.recommendations_count
                ? `You have ${overview.recommendations_count} personalized learning resource(s) saved across your analyses.`
                : 'Run a job analysis to generate learning recommendations for your missing skills.'}
            </Typography>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>Recommended Next Actions</Typography>
            <Stack spacing={1.25}>
              {(overview?.next_actions || []).map((act) => (
                <Stack
                  key={act.title}
                  direction="row"
                  justifyContent="space-between"
                  alignItems="center"
                  onClick={() => navigate(act.route)}
                  sx={{
                    p: 1.25,
                    borderRadius: 2,
                    bgcolor: '#F8FAFC',
                    border: '1px solid #E2E8F0',
                    cursor: 'pointer',
                    '&:hover': { borderColor: 'primary.light', bgcolor: '#EEF2FF' },
                  }}
                >
                  <Stack direction="row" spacing={1.25} alignItems="center">
                    <Chip
                      label={act.priority}
                      size="small"
                      color={act.priority === 'High' ? 'error' : act.priority === 'Medium' ? 'warning' : 'default'}
                    />
                    <Typography variant="body2" fontWeight={500}>{act.title}</Typography>
                  </Stack>
                  <ArrowRight size={16} color="#64748B" />
                </Stack>
              ))}
            </Stack>
          </Card>
        </Grid>
      </Grid>

      {/* Charts */}
      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid item xs={12} lg={7}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Match Score History</Typography>
            {hasAnalyses ? (
              <Box sx={{ height: 270 }}>
                <Line
                  data={scoreHistoryData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { min: 0, max: 100 } },
                    plugins: { legend: { position: 'top' } },
                  }}
                />
              </Box>
            ) : (
              <EmptyChartState message="No analyses yet. Run a job analysis to see your match score history." actionLabel="Analyze Resume" onAction={() => navigate('/analysis')} />
            )}
          </Card>
        </Grid>

        <Grid item xs={12} lg={5}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Skills Distribution by Category</Typography>
            {hasSkills ? (
              <Box sx={{ height: 270, display: 'flex', justifyContent: 'center' }}>
                <Doughnut
                  data={skillsDistData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: 'bottom' } },
                  }}
                />
              </Box>
            ) : (
              <EmptyChartState message="Upload a resume to visualize your extracted skill categories." actionLabel="Upload Resume" onAction={() => navigate('/resumes')} />
            )}
          </Card>
        </Grid>

        <Grid item xs={12} lg={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Matched vs. Missing Skills</Typography>
            {hasAnalyses ? (
              <Box sx={{ height: 250 }}>
                <Bar
                  data={matchedMissingData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: 'top' } },
                    scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
                  }}
                />
              </Box>
            ) : (
              <EmptyChartState message="Skill comparison appears after your first job analysis." />
            )}
          </Card>
        </Grid>

        <Grid item xs={12} lg={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Analysis Activity</Typography>
            {hasAnalyses ? (
              <Box sx={{ height: 250 }}>
                <Bar
                  data={activityData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
                  }}
                />
              </Box>
            ) : (
              <EmptyChartState message="Activity timeline will populate as you run analyses." />
            )}
          </Card>
        </Grid>
      </Grid>

      {/* Recent Resumes & Analyses */}
      <Grid container spacing={2.5}>
        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
              <Typography variant="h6" fontWeight={700}>Recent Resume Uploads</Typography>
              <Button size="small" onClick={() => navigate('/resumes')}>View All</Button>
            </Stack>
            {(activity?.recent_resumes?.length || 0) === 0 ? (
              <Typography variant="body2" color="text.secondary">No resumes uploaded yet.</Typography>
            ) : (
              <Stack spacing={1.25}>
                {activity.recent_resumes.map((r) => (
                  <Stack
                    key={r.id}
                    direction="row"
                    justifyContent="space-between"
                    alignItems="center"
                    sx={{ p: 1.5, borderRadius: 2, border: '1px solid #E2E8F0' }}
                  >
                    <Box sx={{ minWidth: 0 }}>
                      <Typography variant="body2" fontWeight={600} noWrap>{r.filename}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {r.file_type} · {r.skills_count} skill(s) extracted · {new Date(r.created_at).toLocaleDateString()}
                      </Typography>
                    </Box>
                    <Button size="small" onClick={() => navigate(`/analysis?resumeId=${r.id}`)}>Analyze</Button>
                  </Stack>
                ))}
              </Stack>
            )}
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
              <Typography variant="h6" fontWeight={700}>Recent Job Analyses</Typography>
              <Button size="small" onClick={() => navigate('/analysis')}>New</Button>
            </Stack>
            {(activity?.recent_analyses?.length || 0) === 0 ? (
              <Typography variant="body2" color="text.secondary">No analyses completed yet.</Typography>
            ) : (
              <Stack spacing={1.25}>
                {activity.recent_analyses.map((a) => (
                  <Stack
                    key={a.id}
                    direction="row"
                    justifyContent="space-between"
                    alignItems="center"
                    onClick={() => navigate(`/analysis/${a.id}`)}
                    sx={{
                      p: 1.5,
                      borderRadius: 2,
                      border: '1px solid #E2E8F0',
                      cursor: 'pointer',
                      '&:hover': { bgcolor: '#F8FAFC', borderColor: 'primary.light' },
                    }}
                  >
                    <Box sx={{ minWidth: 0 }}>
                      <Typography variant="body2" fontWeight={600} noWrap>{a.job_title}</Typography>
                      <Typography variant="caption" color="text.secondary" noWrap display="block">
                        {a.company_name || 'Company unspecified'} · {a.resume_filename} · {new Date(a.created_at).toLocaleDateString()}
                      </Typography>
                    </Box>
                    <Chip
                      label={`${a.overall_score.toFixed(1)}%`}
                      size="small"
                      sx={{
                        fontWeight: 700,
                        color: '#fff',
                        bgcolor: getScoreColor(a.overall_score),
                      }}
                    />
                  </Stack>
                ))}
              </Stack>
            )}
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}

function EmptyChartState({ message, actionLabel, onAction }) {
  return (
    <Box
      sx={{
        height: 230,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        textAlign: 'center',
        bgcolor: '#F8FAFC',
        borderRadius: 3,
        border: '1px dashed #CBD5E1',
        px: 3,
      }}
    >
      <Typography variant="body2" color="text.secondary" sx={{ mb: actionLabel ? 2 : 0 }}>
        {message}
      </Typography>
      {actionLabel && (
        <Button size="small" variant="outlined" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </Box>
  );
}
