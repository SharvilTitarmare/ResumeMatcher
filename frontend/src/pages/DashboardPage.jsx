import React, { useEffect, useState } from 'react';
import {
  Alert,
  Avatar,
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
  ArrowRight,
  Bookmark,
  BrainCircuit,
  FileText,
  ScanSearch,
  UploadCloud,
  Wrench,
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

const CHART_PALETTE = ['#4338CA', '#7C3AED', '#0284C7', '#059669', '#D97706', '#DC2626', '#EC4899', '#14B8A6'];

export default function DashboardPage() {
  const { user, avatarUrl } = useAuth();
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
          Loading your personalized dashboard...
        </Typography>
      </Box>
    );
  }

  const statCards = [
    { label: 'Uploaded Resumes', val: overview?.total_resumes ?? 0, icon: FileText, color: '#4338CA', bg: '#EEF2FF', to: '/resumes' },
    { label: 'AI Analyses', val: overview?.persisted_ai_analyses ?? 0, icon: BrainCircuit, color: '#7C3AED', bg: '#F5F3FF', to: '/insights' },
    { label: 'JD Match Runs', val: overview?.total_analyses ?? 0, icon: ScanSearch, color: '#0284C7', bg: '#E0F2FE', to: '/analysis' },
    { label: 'Extracted Skills', val: overview?.total_extracted_skills ?? 0, icon: Wrench, color: '#059669', bg: '#D1FAE5', to: '/skills' },
    { label: 'Saved Occupations', val: overview?.saved_occupations_count ?? 0, icon: Bookmark, color: '#D97706', bg: '#FEF3C7', to: '/saved-occupations' },
  ];

  const initials = `${user?.first_name?.[0] || ''}${user?.last_name?.[0] || ''}`.toUpperCase() || 'U';
  const ci = overview?.career_intelligence || {};
  const compPct = overview?.profile_completion?.percentage ?? 0;

  const scoreHistoryData = {
    labels: (analytics?.score_history || []).map((d) => d.label),
    datasets: [
      {
        label: 'JD Match Score (%)',
        data: (analytics?.score_history || []).map((d) => d.overall_score),
        borderColor: '#4338CA',
        backgroundColor: 'rgba(67, 56, 202, 0.12)',
        tension: 0.35,
        fill: true,
      },
      {
        label: 'ATS Heuristic',
        data: (analytics?.score_history || []).map((d) => d.ats_score),
        borderColor: '#7C3AED',
        backgroundColor: 'transparent',
        borderDash: [5, 5],
        tension: 0.35,
      },
    ],
  };

  const skillsDistData = {
    labels: (analytics?.skills_distribution || []).map((d) => d.category),
    datasets: [
      { data: (analytics?.skills_distribution || []).map((d) => d.count), backgroundColor: CHART_PALETTE, borderWidth: 2, borderColor: '#FFFFFF' },
    ],
  };

  const occAlignData = {
    labels: (analytics?.occupation_alignment || []).map((d) => d.label),
    datasets: [
      { label: 'ESCO Alignment (%)', data: (analytics?.occupation_alignment || []).map((d) => d.score), backgroundColor: '#4338CA', borderRadius: 6 },
    ],
  };

  const gapBarData = {
    labels: (analytics?.skill_gaps || []).map((d) => d.skill),
    datasets: [
      { label: 'Recommended by # Top Roles', data: (analytics?.skill_gaps || []).map((d) => d.count), backgroundColor: '#EF4444', borderRadius: 6 },
    ],
  };

  return (
    <Box>
      {/* Welcome & Profile Completion Header */}
      <Card sx={{ p: 3, mb: 3, background: 'linear-gradient(135deg, #FFFFFF 0%, #F5F3FF 100%)' }}>
        <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" alignItems={{ md: 'center' }} spacing={2.5}>
          <Stack direction="row" spacing={2} alignItems="center">
            <Avatar src={avatarUrl || undefined} sx={{ width: 62, height: 62, bgcolor: 'primary.main', fontSize: 22, fontWeight: 700 }}>
              {initials}
            </Avatar>
            <Box>
              <Typography variant="h4" fontWeight={800}>
                Welcome back, {user?.full_name || user?.first_name || user?.username}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Your personalized career intelligence workspace backed by your local database.
              </Typography>
            </Box>
          </Stack>
          <Stack direction="row" spacing={1.25} flexWrap="wrap" useFlexGap>
            <Button variant="outlined" startIcon={<UploadCloud size={16} />} onClick={() => navigate('/resumes')}>Upload Resume</Button>
            <Button variant="contained" startIcon={<BrainCircuit size={16} />} onClick={() => navigate('/insights')}>Analyze Resume</Button>
          </Stack>
        </Stack>

        <Box sx={{ mt: 2.5, pt: 2, borderTop: '1px solid #E2E8F0' }}>
          <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 0.75 }}>
            <Typography variant="caption" fontWeight={700} color="text.secondary">
              PROFILE COMPLETION — {compPct}%
            </Typography>
            {compPct < 100 && (
              <Button size="small" onClick={() => navigate('/profile')}>Complete Profile</Button>
            )}
          </Stack>
          <LinearProgress variant="determinate" value={compPct} sx={{ height: 8, borderRadius: 4 }} />
        </Box>
      </Card>

      {error && <Alert severity="error" sx={{ mb: 3 }}>{error}</Alert>}

      {/* Stat Cards */}
      <Grid container spacing={2.25} sx={{ mb: 3 }}>
        {statCards.map(({ label, val, icon: Icon, color, bg, to }) => (
          <Grid item xs={6} sm={4} lg={2.4} key={label}>
            <Card onClick={() => navigate(to)} sx={{ cursor: 'pointer', '&:hover': { borderColor: 'primary.light' } }}>
              <CardContent sx={{ p: 2.25 }}>
                <Stack direction="row" justifyContent="space-between" alignItems="flex-start">
                  <Box>
                    <Typography variant="caption" color="text.secondary" fontWeight={600}>{label}</Typography>
                    <Typography variant="h4" fontWeight={800} sx={{ mt: 0.5 }}>{val}</Typography>
                  </Box>
                  <Box sx={{ width: 36, height: 36, borderRadius: 2, bgcolor: bg, color, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <Icon size={18} />
                  </Box>
                </Stack>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {/* Career Intelligence Summary + Next Actions */}
      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid item xs={12} md={7}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.5 }}>
              <Typography variant="h6" fontWeight={700}>Career Intelligence Snapshot</Typography>
              <Button size="small" onClick={() => navigate('/career')}>Full Recommendations</Button>
            </Stack>
            {ci.latest_predicted_category ? (
              <Stack spacing={1.75}>
                <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" useFlexGap>
                  <Typography variant="body2" color="text.secondary">Predicted Category:</Typography>
                  <Chip label={`${ci.latest_predicted_category} (${ci.latest_confidence_pct ?? 0}%)`} color="primary" size="small" />
                  <Typography variant="caption" color="text.secondary">from {ci.latest_analyzed_resume}</Typography>
                </Stack>
                <Box>
                  <Typography variant="caption" fontWeight={700} color="text.secondary">Top Extracted Skills</Typography>
                  <Stack direction="row" spacing={0.6} flexWrap="wrap" useFlexGap sx={{ mt: 0.5 }}>
                    {(ci.top_extracted_skills || []).map((sk) => (
                      <Chip key={sk} label={sk} size="small" sx={{ bgcolor: '#EEF2FF', color: '#3730A3' }} />
                    ))}
                  </Stack>
                </Box>
                {(ci.identified_skill_gaps?.length || 0) > 0 && (
                  <Box>
                    <Typography variant="caption" fontWeight={700} color="error.dark">Top Skill Gaps to Close</Typography>
                    <Stack direction="row" spacing={0.6} flexWrap="wrap" useFlexGap sx={{ mt: 0.5 }}>
                      {ci.identified_skill_gaps.slice(0, 6).map((g) => (
                        <Chip key={g.skill} label={g.skill} size="small" sx={{ bgcolor: '#FEE2E2', color: '#991B1B' }} />
                      ))}
                    </Stack>
                  </Box>
                )}
              </Stack>
            ) : (
              <EmptyBox message="Upload a resume and run Analyze Resume to populate your predicted category, ESCO occupation recommendations, and skill gaps." label="Analyze Resume" onClick={() => navigate('/insights')} />
            )}
          </Card>
        </Grid>

        <Grid item xs={12} md={5}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>Recommended Next Actions</Typography>
            {(overview?.next_actions?.length || 0) === 0 ? (
              <Typography variant="body2" color="text.secondary">You&apos;re all caught up! Keep exploring occupations or updating your resume.</Typography>
            ) : (
              <Stack spacing={1.25}>
                {overview.next_actions.map((act) => (
                  <Stack
                    key={act.title}
                    direction="row"
                    justifyContent="space-between"
                    alignItems="center"
                    onClick={() => navigate(act.route)}
                    sx={{ p: 1.25, borderRadius: 2, bgcolor: '#F8FAFC', border: '1px solid #E2E8F0', cursor: 'pointer', '&:hover': { bgcolor: '#EEF2FF', borderColor: 'primary.light' } }}
                  >
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Chip label={act.priority} size="small" color={act.priority === 'High' ? 'error' : act.priority === 'Medium' ? 'warning' : 'default'} />
                      <Typography variant="body2" fontWeight={500}>{act.title}</Typography>
                    </Stack>
                    <ArrowRight size={15} color="#64748B" />
                  </Stack>
                ))}
              </Stack>
            )}
          </Card>
        </Grid>
      </Grid>

      {/* Visualizations */}
      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid item xs={12} lg={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Top Recommended Occupations (ESCO Alignment)</Typography>
            {(analytics?.occupation_alignment?.length || 0) > 0 ? (
              <Box sx={{ height: 240 }}>
                <Bar data={occAlignData} options={{ indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { min: 0, max: 100 } } }} />
              </Box>
            ) : (
              <EmptyBox message="Run Analyze Resume to visualize your top ESCO occupation alignment." />
            )}
          </Card>
        </Grid>

        <Grid item xs={12} lg={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Career Skill-Gap Frequency</Typography>
            {(analytics?.skill_gaps?.length || 0) > 0 ? (
              <Box sx={{ height: 240 }}>
                <Bar data={gapBarData} options={{ indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { precision: 0 } } } }} />
              </Box>
            ) : (
              <EmptyBox message="Skill gaps across your recommended occupations appear after an AI resume analysis." />
            )}
          </Card>
        </Grid>

        <Grid item xs={12} lg={7}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>JD Match Score History</Typography>
            {(analytics?.score_history?.length || 0) > 0 ? (
              <Box sx={{ height: 240 }}>
                <Line data={scoreHistoryData} options={{ responsive: true, maintainAspectRatio: false, scales: { y: { min: 0, max: 100 } } }} />
              </Box>
            ) : (
              <EmptyBox message="No JD match analyses yet." label="Run JD Analysis" onClick={() => navigate('/analysis')} />
            )}
          </Card>
        </Grid>

        <Grid item xs={12} lg={5}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Skills Distribution</Typography>
            {(analytics?.skills_distribution?.length || 0) > 0 ? (
              <Box sx={{ height: 240 }}>
                <Doughnut data={skillsDistData} options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }} />
              </Box>
            ) : (
              <EmptyBox message="Upload a resume to see your skill category breakdown." />
            )}
          </Card>
        </Grid>
      </Grid>

      {/* Activity Feed & Recently Analyzed Resumes */}
      <Grid container spacing={2.5}>
        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.5 }}>
              <Typography variant="h6" fontWeight={700}>Recent AI Analyses</Typography>
              <Button size="small" onClick={() => navigate('/resumes')}>Resume History</Button>
            </Stack>
            {(activity?.recent_ai_analyses?.length || 0) === 0 ? (
              <Typography variant="body2" color="text.secondary">No AI resume analyses saved yet.</Typography>
            ) : (
              <Stack spacing={1.25}>
                {activity.recent_ai_analyses.map((a) => (
                  <Stack
                    key={a.id}
                    direction="row"
                    justifyContent="space-between"
                    alignItems="center"
                    onClick={() => navigate(`/insights?analysisId=${a.id}`)}
                    sx={{ p: 1.4, borderRadius: 2, border: '1px solid #E2E8F0', cursor: 'pointer', '&:hover': { bgcolor: '#F8FAFC' } }}
                  >
                    <Box sx={{ minWidth: 0 }}>
                      <Typography variant="body2" fontWeight={600} noWrap>{a.resume_filename}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {a.esco_skills_count} ESCO skills · {new Date(a.created_at).toLocaleString()}
                      </Typography>
                    </Box>
                    <Chip label={a.predicted_category || 'N/A'} size="small" color="primary" />
                  </Stack>
                ))}
              </Stack>
            )}
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5 }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>Recent Activity Log</Typography>
            {(overview?.recent_activities?.length || 0) === 0 ? (
              <Typography variant="body2" color="text.secondary">No recent activities recorded yet.</Typography>
            ) : (
              <Stack spacing={1}>
                {overview.recent_activities.map((act) => (
                  <Stack key={act.id} direction="row" justifyContent="space-between" alignItems="center" sx={{ p: 1.15, borderRadius: 2, bgcolor: '#F8FAFC' }}>
                    <Typography variant="body2" sx={{ pr: 1 }}>{act.activity_description}</Typography>
                    <Typography variant="caption" color="text.secondary" sx={{ whiteSpace: 'nowrap' }}>
                      {new Date(act.created_at).toLocaleDateString()}
                    </Typography>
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

function EmptyBox({ message, label, onClick }) {
  return (
    <Box sx={{ p: 3, textAlign: 'center', bgcolor: '#F8FAFC', borderRadius: 3, border: '1px dashed #CBD5E1', minHeight: 160, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
      <Typography variant="body2" color="text.secondary" sx={{ mb: label ? 1.5 : 0 }}>{message}</Typography>
      {label && <Button size="small" variant="outlined" onClick={onClick}>{label}</Button>}
    </Box>
  );
}
