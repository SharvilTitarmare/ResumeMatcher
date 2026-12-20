import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Divider,
  Grid,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';
import { ArrowLeft, Download, ExternalLink, MessageSquare } from 'lucide-react';
import { useNavigate, useParams } from 'react-router-dom';
import ScoreCircle, { getScoreColor } from '../components/common/ScoreCircle';
import { useToast } from '../context/ToastContext';
import { analysisService } from '../services/analysisService';
import { extractErrorMessage } from '../services/api';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

export default function AnalysisResultPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const res = await analysisService.get(id);
        if (active) setData(res);
      } catch (err) {
        if (active) setError(extractErrorMessage(err, 'Analysis not found.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => { active = false; };
  }, [id]);

  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      await analysisService.downloadPdf(id);
      showToast('PDF report downloaded!', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Failed to download PDF report.'), 'error');
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return <Box sx={{ py: 12, textAlign: 'center' }}><CircularProgress /></Box>;
  }

  if (error || !data) {
    return (
      <Box>
        <Alert severity="error" sx={{ mb: 2 }}>{error || 'Analysis not found.'}</Alert>
        <Button startIcon={<ArrowLeft size={16} />} onClick={() => navigate('/analysis')}>Back to Analysis</Button>
      </Box>
    );
  }

  const weights = data.weights_used || {};
  const components = [
    {
      key: 'tfidf',
      label: 'TF-IDF Similarity',
      score: data.tfidf_score,
      available: data.tfidf_score !== null && data.tfidf_score !== undefined,
      desc: 'Lexical cosine similarity using unigrams and bigrams (max 5,000 features).',
    },
    {
      key: 'keyword',
      label: 'Keyword Overlap',
      score: data.keyword_score,
      available: data.keyword_score !== null && data.keyword_score !== undefined,
      desc: 'Coverage of TF-IDF-prioritized job description terms in your resume.',
    },
    {
      key: 'semantic',
      label: 'Semantic Similarity',
      score: data.semantic_score,
      available: Boolean(data.semantic_available && data.semantic_score !== null),
      desc: data.semantic_available
        ? `Sentence-embedding similarity using ${data.semantic_model}.`
        : 'Unavailable — no SentenceTransformer model could be loaded.',
    },
    {
      key: 'skill',
      label: 'Skill Matching',
      score: data.skill_score,
      available: data.skill_score !== null && data.skill_score !== undefined,
      desc: 'Proportion of extracted job-description skills present in your resume.',
    },
    {
      key: 'experience',
      label: 'Experience Match',
      score: data.experience_score,
      available: Boolean(data.experience_available && data.experience_score !== null),
      desc: data.experience_details?.note || 'Compares detected full-time experience against job requirements.',
    },
  ];

  const availableComps = components.filter((c) => c.available);
  const barData = {
    labels: availableComps.map((c) => c.label),
    datasets: [
      {
        label: 'Score (%)',
        data: availableComps.map((c) => Number((c.score * 100).toFixed(1))),
        backgroundColor: availableComps.map((c) => getScoreColor(c.score * 100)),
        borderRadius: 8,
      },
    ],
  };

  const allSkillsTable = [
    ...(data.matched_skills || []),
    ...(data.missing_skills || []),
    ...(data.additional_skills || []),
  ];

  const atsFeedbackList = data.ats_feedback?.feedback || [];

  return (
    <Box>
      {/* Top bar */}
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        justifyContent="space-between"
        alignItems={{ xs: 'flex-start', sm: 'center' }}
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Box>
          <Button size="small" startIcon={<ArrowLeft size={16} />} onClick={() => navigate('/analysis')} sx={{ mb: 0.75, ml: -1 }}>
            Back to Analyses
          </Button>
          <Typography variant="h4" fontWeight={800}>{data.job_description?.job_title}</Typography>
          <Typography variant="body2" color="text.secondary">
            {data.job_description?.company_name || 'Company unspecified'} · Resume: {data.resume_filename} ·{' '}
            {new Date(data.created_at).toLocaleString()}
          </Typography>
        </Box>
        <Stack direction="row" spacing={1.25}>
          <Button variant="outlined" startIcon={<MessageSquare size={17} />} onClick={() => navigate('/advisor')}>
            Ask Career Advisor
          </Button>
          <Button variant="contained" startIcon={<Download size={17} />} onClick={handleDownloadPdf} disabled={downloading}>
            {downloading ? 'Generating...' : 'Download PDF Report'}
          </Button>
        </Stack>
      </Stack>

      {/* Overall Score + Breakdown */}
      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid item xs={12} md={4}>
          <Card sx={{ p: 3, textAlign: 'center', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center' }}>
            <Typography variant="overline" color="text.secondary" fontWeight={700}>
              OVERALL COMPATIBILITY
            </Typography>
            <Box sx={{ my: 2 }}>
              <ScoreCircle value={data.overall_score} size={170} label={data.compatibility_category} />
            </Box>
            <Chip
              label={`ATS Heuristic: ${data.ats_score.toFixed(1)} / 100`}
              variant="outlined"
              color="primary"
              sx={{ mb: 2, fontWeight: 600 }}
            />
            <Typography variant="caption" color="text.secondary" lineHeight={1.5}>
              Application-defined compatibility estimate — not an external vendor ATS score or hiring guarantee.
            </Typography>
          </Card>
        </Grid>

        <Grid item xs={12} md={8}>
          <Card sx={{ p: 3, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>Score Breakdown</Typography>
            <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 2 }}>
              {data.scoring_note}
            </Typography>
            {availableComps.length > 0 && (
              <Box sx={{ height: 190, mb: 2.5 }}>
                <Bar
                  data={barData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: { y: { min: 0, max: 100 } },
                  }}
                />
              </Box>
            )}
            <Stack spacing={1.5}>
              {components.map((c) => {
                const effW = weights[c.key] ? `${(weights[c.key] * 100).toFixed(1)}% weight` : 'Excluded';
                return (
                  <Box key={c.key}>
                    <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 0.4 }}>
                      <Typography variant="body2" fontWeight={600}>
                        {c.label}{' '}
                        <Typography component="span" variant="caption" color="text.secondary">
                          ({effW})
                        </Typography>
                      </Typography>
                      {c.available ? (
                        <Typography variant="body2" fontWeight={700} sx={{ color: getScoreColor(c.score * 100) }}>
                          {(c.score * 100).toFixed(1)}%
                        </Typography>
                      ) : (
                        <Chip label="Unavailable" size="small" />
                      )}
                    </Stack>
                    {c.available && (
                      <LinearProgress
                        variant="determinate"
                        value={c.score * 100}
                        sx={{
                          height: 7,
                          borderRadius: 4,
                          bgcolor: '#E2E8F0',
                          '& .MuiLinearProgress-bar': { bgcolor: getScoreColor(c.score * 100) },
                        }}
                      />
                    )}
                    <Typography variant="caption" color="text.secondary">{c.desc}</Typography>
                  </Box>
                );
              })}
            </Stack>
          </Card>
        </Grid>
      </Grid>

      {/* Experience & Education Comparison */}
      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
              <Typography variant="h6" fontWeight={700}>Experience Analysis</Typography>
              <Chip
                label={data.experience_available ? `${(data.experience_score * 100).toFixed(0)}%` : 'Unavailable'}
                size="small"
                color={data.experience_available ? 'primary' : 'default'}
              />
            </Stack>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
              {data.experience_details?.note}
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block">
              Full-time detected: {data.experience_details?.candidate?.full_time_years ?? 'Not detected'} yrs ·{' '}
              Internship detected: {data.experience_details?.candidate?.internship_years ?? 0} yrs (tracked separately)
            </Typography>
          </Card>
        </Grid>
        <Grid item xs={12} md={6}>
          <Card sx={{ p: 2.5, height: '100%' }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
              <Typography variant="h6" fontWeight={700}>Education Analysis</Typography>
              <Chip
                label={data.education_available ? `${(data.education_score * 100).toFixed(0)}%` : 'Unavailable'}
                size="small"
                color={data.education_available ? 'primary' : 'default'}
              />
            </Stack>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
              {data.education_details?.note}
            </Typography>
            <Typography variant="caption" color="text.secondary" display="block">
              Candidate degree: {data.education_details?.candidate?.highest_degree || 'Not detected'} ·{' '}
              Required: {data.education_details?.required_degree || 'Not specified'}
            </Typography>
          </Card>
        </Grid>
      </Grid>

      {/* Skills Chips & Table */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Skills Analysis</Typography>
        <Grid container spacing={2} sx={{ mb: 3 }}>
          <Grid item xs={12} md={4}>
            <Typography variant="subtitle2" fontWeight={700} sx={{ color: '#065F46', mb: 1 }}>
              Matched Skills ({data.matched_skills?.length || 0})
            </Typography>
            <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
              {(data.matched_skills || []).length === 0 ? (
                <Typography variant="caption" color="text.secondary">None matched</Typography>
              ) : data.matched_skills.map((s) => (
                <Chip key={s.name} label={s.name} size="small" sx={{ bgcolor: '#D1FAE5', color: '#065F46' }} />
              ))}
            </Stack>
          </Grid>
          <Grid item xs={12} md={4}>
            <Typography variant="subtitle2" fontWeight={700} sx={{ color: '#991B1B', mb: 1 }}>
              Missing Skills ({data.missing_skills?.length || 0})
            </Typography>
            <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
              {(data.missing_skills || []).length === 0 ? (
                <Typography variant="caption" color="text.secondary">No catalog skills missing</Typography>
              ) : data.missing_skills.map((s) => (
                <Chip key={s.name} label={s.name} size="small" sx={{ bgcolor: '#FEE2E2', color: '#991B1B' }} />
              ))}
            </Stack>
          </Grid>
          <Grid item xs={12} md={4}>
            <Typography variant="subtitle2" fontWeight={700} sx={{ color: '#3730A3', mb: 1 }}>
              Additional Skills ({data.additional_skills?.length || 0})
            </Typography>
            <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
              {(data.additional_skills || []).length === 0 ? (
                <Typography variant="caption" color="text.secondary">None extra</Typography>
              ) : data.additional_skills.map((s) => (
                <Chip key={s.name} label={s.name} size="small" sx={{ bgcolor: '#EEF2FF', color: '#3730A3' }} />
              ))}
            </Stack>
          </Grid>
        </Grid>

        {allSkillsTable.length > 0 && (
          <TableContainer sx={{ maxHeight: 340 }}>
            <Table size="small" stickyHeader>
              <TableHead>
                <TableRow>
                  <TableCell sx={{ fontWeight: 700 }}>Skill</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Category</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Status</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Relevance</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>In Job Description</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {allSkillsTable.map((s, idx) => (
                  <TableRow key={`${s.name}-${s.status}-${idx}`}>
                    <TableCell sx={{ fontWeight: 600 }}>{s.name}</TableCell>
                    <TableCell>{s.category}</TableCell>
                    <TableCell>
                      <Chip
                        label={s.status}
                        size="small"
                        color={s.status === 'Matched' ? 'success' : s.status === 'Missing' ? 'error' : 'info'}
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell>{s.relevance}</TableCell>
                    <TableCell>{s.in_job_description ? `Yes (${s.jd_mentions}×)` : 'No'}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Card>

      {/* Keyword Overlap */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.5 }}>
          <Typography variant="h6" fontWeight={700}>Keyword Overlap Analysis</Typography>
          <Chip
            label={`Coverage: ${data.keyword_details?.keyword_coverage_pct ?? 0}%`}
            size="small"
            color="primary"
            variant="outlined"
          />
        </Stack>
        <Grid container spacing={2}>
          <Grid item xs={12} md={6}>
            <Typography variant="subtitle2" fontWeight={700} color="success.dark" sx={{ mb: 1 }}>
              Matched JD Keywords ({data.keyword_details?.matched_keywords?.length || 0})
            </Typography>
            <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
              {(data.keyword_details?.matched_keywords || []).map((k) => (
                <Chip key={k.keyword} label={k.keyword} size="small" sx={{ bgcolor: '#ECFDF5', color: '#065F46' }} />
              ))}
            </Stack>
          </Grid>
          <Grid item xs={12} md={6}>
            <Typography variant="subtitle2" fontWeight={700} color="error.dark" sx={{ mb: 1 }}>
              Missing JD Keywords ({data.keyword_details?.missing_keywords?.length || 0})
            </Typography>
            <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
              {(data.keyword_details?.missing_keywords || []).map((k) => (
                <Chip key={k.keyword} label={k.keyword} size="small" sx={{ bgcolor: '#FEF2F2', color: '#991B1B' }} />
              ))}
            </Stack>
          </Grid>
        </Grid>
      </Card>

      {/* ATS Feedback */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="h6" fontWeight={700}>ATS Optimization Feedback (Heuristic)</Typography>
          <Chip label={`${data.ats_score.toFixed(1)} / 100`} color="primary" sx={{ fontWeight: 700 }} />
        </Stack>
        <Alert severity="info" sx={{ mb: 2 }}>{data.ats_feedback?.disclaimer}</Alert>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ fontWeight: 700 }}>Priority</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Category</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Issue</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Suggestion</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {atsFeedbackList.map((f, i) => (
                <TableRow key={i}>
                  <TableCell>
                    <Chip
                      label={f.priority}
                      size="small"
                      color={f.priority === 'High' ? 'error' : f.priority === 'Medium' ? 'warning' : 'default'}
                    />
                  </TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>{f.category}</TableCell>
                  <TableCell>{f.issue}</TableCell>
                  <TableCell>{f.suggestion}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      {/* Learning Recommendations */}
      <Card sx={{ p: 3 }}>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
          <Typography variant="h6" fontWeight={700}>Learning Recommendations for Missing Skills</Typography>
          <Button size="small" onClick={() => navigate(`/recommendations?analysisId=${data.id}`)}>
            Open Full Roadmap
          </Button>
        </Stack>
        {(data.recommendations?.length || 0) === 0 ? (
          <Typography variant="body2" color="text.secondary">
            No missing catalog skills required recommendations for this analysis.
          </Typography>
        ) : (
          <Grid container spacing={2}>
            {data.recommendations.slice(0, 9).map((rec) => (
              <Grid item xs={12} sm={6} md={4} key={rec.id}>
                <Card variant="outlined" sx={{ p: 2, height: '100%', display: 'flex', flexDirection: 'column' }}>
                  <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.75 }}>
                    <Chip label={rec.skill_name} size="small" color="primary" />
                    <Typography variant="caption" color="text.secondary">{rec.provider}</Typography>
                  </Stack>
                  <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>{rec.course_title}</Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ mb: 1.5, flexGrow: 1 }}>
                    {rec.description}
                  </Typography>
                  <Divider sx={{ mb: 1 }} />
                  <Button
                    size="small"
                    endIcon={<ExternalLink size={14} />}
                    href={rec.course_url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Open Resource
                  </Button>
                </Card>
              </Grid>
            ))}
          </Grid>
        )}
      </Card>
    </Box>
  );
}
