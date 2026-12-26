import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Divider,
  FormControl,
  Grid,
  InputLabel,
  LinearProgress,
  MenuItem,
  Select,
  Stack,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tabs,
  Typography,
} from '@mui/material';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut } from 'react-chartjs-2';
import {
  BrainCircuit,
  Briefcase,
  CheckCircle2,
  Compass,
  Sparkles,
  UploadCloud,
} from 'lucide-react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { intelligenceService } from '../services/intelligenceService';
import { resumeService } from '../services/resumeService';

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

const REUSE_COLORS = ['#4338CA', '#7C3AED', '#0D9488', '#D97706'];

export default function AIInsightsPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [tab, setTab] = useState(0);
  const [resumes, setResumes] = useState([]);
  const [selectedId, setSelectedId] = useState(params.get('resumeId') || '');
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [insight, setInsight] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [status, setStatus] = useState(null);
  const [error, setError] = useState('');
  const initRanRef = useRef(false);

  const runAnalysis = useCallback(async (id) => {
    if (!id) return;
    setRunning(true);
    setError('');
    try {
      const res = await intelligenceService.analyzeResume(Number(id));
      setInsight(res);
      showToast('AI & ESCO analysis complete!', 'success');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run AI intelligence analysis.'));
    } finally {
      setRunning(false);
    }
  }, [showToast]);

  useEffect(() => {
    if (initRanRef.current) return;
    initRanRef.current = true;
    async function init() {
      setLoading(true);
      try {
        const [rList, st] = await Promise.all([resumeService.list(), intelligenceService.status()]);
        setResumes(rList);
        setStatus(st);
        intelligenceService.modelMetrics().then(setMetrics).catch(() => {});
        const savedAnalysisId = params.get('analysisId');
        if (savedAnalysisId) {
          const saved = await intelligenceService.getAnalysis(Number(savedAnalysisId));
          setInsight(saved);
          if (saved?.resume?.id) setSelectedId(String(saved.resume.id));
        } else {
          const initialId = params.get('resumeId') || (rList.length > 0 ? String(rList[0].id) : '');
          setSelectedId(initialId);
          if (initialId) {
            await runAnalysis(initialId);
          }
        }
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (loading) {
    return (
      <Box sx={{ py: 12, textAlign: 'center' }}>
        <CircularProgress />
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          Loading trained ML classifier and ESCO knowledge base...
        </Typography>
      </Box>
    );
  }

  const clf = insight?.classification;
  const topPreds = clf?.top_predictions || [];
  const probChartData = {
    labels: topPreds.map((p) => p.category_display),
    datasets: [
      {
        label: 'Probability (%)',
        data: topPreds.map((p) => p.confidence_pct),
        backgroundColor: topPreds.map((_, i) => (i === 0 ? '#4338CA' : '#818CF8')),
        borderRadius: 6,
      },
    ],
  };

  const reuseEntries = Object.entries(insight?.esco_skill_summary?.by_reuse_level || {});
  const reuseChartData = {
    labels: reuseEntries.map(([k]) => k),
    datasets: [
      {
        data: reuseEntries.map(([, v]) => v),
        backgroundColor: REUSE_COLORS,
        borderColor: '#FFFFFF',
        borderWidth: 2,
      },
    ],
  };

  return (
    <Box>
      <Stack
        direction={{ xs: 'column', md: 'row' }}
        justifyContent="space-between"
        alignItems={{ xs: 'flex-start', md: 'center' }}
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Box>
          <Stack direction="row" spacing={1.25} alignItems="center">
            <Typography variant="h4" fontWeight={800}>AI Resume Insights</Typography>
            <Chip
              icon={<BrainCircuit size={14} />}
              label={status?.classifier_available ? 'ML Model Active' : 'Model Unavailable'}
              color={status?.classifier_available ? 'success' : 'default'}
              size="small"
            />
          </Stack>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Trained resume category classification, ESCO v1.0.8 standardized skills, and essential-skill occupation recommendations.
          </Typography>
        </Box>
        <Button variant="outlined" startIcon={<Compass size={16} />} onClick={() => navigate('/esco')}>
          Open ESCO Explorer
        </Button>
      </Stack>

      {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}

      {/* Selector Bar */}
      {resumes.length === 0 ? (
        <Card sx={{ p: 4, textAlign: 'center', mb: 3 }}>
          <UploadCloud size={36} color="#4338CA" />
          <Typography variant="h6" fontWeight={700} sx={{ mt: 1, mb: 0.5 }}>Upload a Resume to Begin</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
            Upload a PDF, DOCX, or TXT resume to run ML category prediction, ESCO skill extraction, and occupation recommendations.
          </Typography>
          <Button variant="contained" onClick={() => navigate('/resumes')}>Upload Resume</Button>
        </Card>
      ) : (
        <Card sx={{ p: 2.5, mb: 3 }}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} alignItems={{ sm: 'center' }}>
            <FormControl fullWidth size="small">
              <InputLabel id="ai-resume-sel">Select Uploaded Resume</InputLabel>
              <Select
                labelId="ai-resume-sel"
                label="Select Uploaded Resume"
                value={selectedId}
                onChange={(e) => setSelectedId(e.target.value)}
              >
                {resumes.map((r) => (
                  <MenuItem key={r.id} value={String(r.id)}>
                    {r.filename} ({r.file_type})
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <Button
              variant="contained"
              startIcon={running ? <CircularProgress size={16} color="inherit" /> : <Sparkles size={16} />}
              disabled={running || !selectedId}
              onClick={() => runAnalysis(selectedId)}
              sx={{ minWidth: 190 }}
            >
              {running ? 'Analyzing...' : 'Run AI Pipeline'}
            </Button>
          </Stack>
          {running && <LinearProgress sx={{ mt: 2, borderRadius: 4 }} />}
        </Card>
      )}

      <Tabs value={tab} onChange={(_e, v) => setTab(v)} sx={{ mb: 3 }}>
        <Tab label="Resume Intelligence" />
        <Tab label="Model Evaluation Metrics" />
      </Tabs>

      {tab === 0 ? (
        insight ? (
          <Stack spacing={3}>
            <Alert severity="info">{insight.scope_disclaimer}</Alert>

            {/* Prediction + Reuse Distribution */}
            <Grid container spacing={2.5}>
              <Grid item xs={12} md={7}>
                <Card sx={{ p: 3, height: '100%' }}>
                  <Stack direction="row" justifyContent="space-between" alignItems="flex-start" sx={{ mb: 2 }}>
                    <Box>
                      <Typography variant="overline" color="text.secondary" fontWeight={700}>
                        ML CATEGORY PREDICTION
                      </Typography>
                      <Typography variant="h4" fontWeight={800} color="primary.main">
                        {clf?.available ? clf.category_display : 'Unavailable'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Algorithm: {clf?.model_algorithm || 'N/A'} · Trained on Kaggle Resume.csv (24 categories)
                      </Typography>
                    </Box>
                    {clf?.available && (
                      <Chip
                        label={`${clf.confidence_pct}% confidence`}
                        color="primary"
                        sx={{ fontWeight: 700, fontSize: 13 }}
                      />
                    )}
                  </Stack>

                  {clf?.low_confidence && (
                    <Alert severity="warning" sx={{ mb: 2 }}>
                      {clf.low_confidence_note}
                    </Alert>
                  )}

                  {topPreds.length > 0 && (
                    <Box sx={{ height: 220 }}>
                      <Bar
                        data={probChartData}
                        options={{
                          indexAxis: 'y',
                          responsive: true,
                          maintainAspectRatio: false,
                          plugins: { legend: { display: false } },
                          scales: { x: { min: 0, max: 100 } },
                        }}
                      />
                    </Box>
                  )}

                  {insight.category_esco_mapping && (
                    <Box sx={{ mt: 2, p: 1.75, borderRadius: 2, bgcolor: '#F8FAFC', border: '1px solid #E2E8F0' }}>
                      <Typography variant="caption" fontWeight={700} color="primary.dark" display="block">
                        ESCO/ISCO Cluster Mapping ({insight.category_esco_mapping.mapped_occupation_count} occupations)
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        ISCO Prefixes: {insight.category_esco_mapping.isco_prefixes.join(', ')} — {insight.category_esco_mapping.note}
                      </Typography>
                    </Box>
                  )}
                </Card>
              </Grid>

              <Grid item xs={12} md={5}>
                <Card sx={{ p: 3, height: '100%' }}>
                  <Typography variant="h6" fontWeight={700} sx={{ mb: 0.5 }}>
                    ESCO Skills Profile
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    {insight.esco_skill_summary?.total_extracted || 0} standardized ESCO skills extracted ·{' '}
                    {insight.esco_skill_summary?.by_type?.['skill/competence'] || 0} competencies,{' '}
                    {insight.esco_skill_summary?.by_type?.knowledge || 0} knowledge areas.
                  </Typography>
                  {reuseEntries.length > 0 ? (
                    <Box sx={{ height: 220 }}>
                      <Doughnut
                        data={reuseChartData}
                        options={{
                          responsive: true,
                          maintainAspectRatio: false,
                          plugins: { legend: { position: 'bottom' } },
                        }}
                      />
                    </Box>
                  ) : (
                    <Typography variant="body2" color="text.secondary">No ESCO skills extracted.</Typography>
                  )}
                </Card>
              </Grid>
            </Grid>

            {/* Occupation Recommendations */}
            <Card sx={{ p: 3 }}>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5 }}>
                <Briefcase size={20} color="#4338CA" />
                <Typography variant="h6" fontWeight={700}>
                  Top ESCO Occupation Recommendations ({insight.occupation_recommendations?.length || 0})
                </Typography>
              </Stack>
              <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 2.5 }}>
                Ranked by IDF-weighted skill overlap against ESCO essential (75%) and optional (25%) skill lists.
                Missing essential skills show concrete gaps to explore.
              </Typography>

              {(insight.occupation_recommendations?.length || 0) === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  Insufficient ESCO skill overlap found to rank occupations.
                </Typography>
              ) : (
                <Grid container spacing={2.25}>
                  {insight.occupation_recommendations.map((occ) => (
                    <Grid item xs={12} md={6} key={occ.id}>
                      <Card variant="outlined" sx={{ p: 2.25, height: '100%' }}>
                        <Stack direction="row" justifyContent="space-between" alignItems="flex-start" sx={{ mb: 1 }}>
                          <Box sx={{ pr: 1 }}>
                            <Typography variant="subtitle1" fontWeight={700} sx={{ textTransform: 'capitalize' }}>
                              {occ.label}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              ISCO {occ.isco_group} · {occ.isco_major_name}
                            </Typography>
                          </Box>
                          <Stack alignItems="flex-end" spacing={0.5}>
                            <Chip
                              label={`${occ.alignment_score}% alignment`}
                              size="small"
                              color={occ.alignment_score >= 25 ? 'primary' : 'default'}
                              sx={{ fontWeight: 700 }}
                            />
                            {occ.in_predicted_category_cluster && (
                              <Chip label="Matches Predicted Cluster" size="small" color="success" variant="outlined" />
                            )}
                          </Stack>
                        </Stack>

                        <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5, fontSize: 13 }}>
                          {occ.description}
                        </Typography>

                        <Stack direction="row" spacing={2} sx={{ mb: 1.5 }}>
                          <Box sx={{ flex: 1 }}>
                            <Typography variant="caption" fontWeight={600} color="text.secondary">
                              Essential: {occ.matched_essential_count}/{occ.total_essential_count} ({occ.essential_coverage_pct}%)
                            </Typography>
                            <LinearProgress variant="determinate" value={occ.essential_coverage_pct} sx={{ height: 6, borderRadius: 3, mt: 0.3 }} />
                          </Box>
                          <Box sx={{ flex: 1 }}>
                            <Typography variant="caption" fontWeight={600} color="text.secondary">
                              Optional: {occ.matched_optional_count}/{occ.total_optional_count} ({occ.optional_coverage_pct}%)
                            </Typography>
                            <LinearProgress variant="determinate" color="secondary" value={occ.optional_coverage_pct} sx={{ height: 6, borderRadius: 3, mt: 0.3 }} />
                          </Box>
                        </Stack>

                        {occ.matched_essential_skills?.length > 0 && (
                          <Box sx={{ mb: 1 }}>
                            <Typography variant="caption" fontWeight={700} sx={{ color: '#065F46' }}>Matched Essential:</Typography>
                            <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap sx={{ mt: 0.4 }}>
                              {occ.matched_essential_skills.slice(0, 6).map((s) => (
                                <Chip key={s.id} label={s.label} size="small" sx={{ bgcolor: '#D1FAE5', color: '#065F46', fontSize: 11 }} />
                              ))}
                            </Stack>
                          </Box>
                        )}

                        {occ.missing_essential_skills?.length > 0 && (
                          <Box>
                            <Typography variant="caption" fontWeight={700} sx={{ color: '#991B1B' }}>Missing Essential (Skill Gaps):</Typography>
                            <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap sx={{ mt: 0.4 }}>
                              {occ.missing_essential_skills.slice(0, 6).map((s) => (
                                <Chip key={s.id} label={s.label} size="small" sx={{ bgcolor: '#FEE2E2', color: '#991B1B', fontSize: 11 }} />
                              ))}
                            </Stack>
                          </Box>
                        )}
                      </Card>
                    </Grid>
                  ))}
                </Grid>
              )}
            </Card>

            {/* Extracted Skills */}
            <Grid container spacing={2.5}>
              <Grid item xs={12} md={5}>
                <Card sx={{ p: 3, height: '100%' }}>
                  <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>
                    Curated Tech & Soft Skills ({insight.resume?.curated_skills?.length || 0})
                  </Typography>
                  <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                    {(insight.resume?.curated_skills || []).map((s) => (
                      <Chip
                        key={s.name}
                        icon={<CheckCircle2 size={13} />}
                        label={`${s.name} · ${s.category}`}
                        size="small"
                        sx={{ bgcolor: '#EEF2FF', color: '#3730A3' }}
                      />
                    ))}
                  </Stack>
                </Card>
              </Grid>
              <Grid item xs={12} md={7}>
                <Card sx={{ p: 3, height: '100%' }}>
                  <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>
                    Extracted ESCO Standardized Skills ({insight.esco_skills?.length || 0})
                  </Typography>
                  <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                    {(insight.esco_skills || []).map((s) => (
                      <Chip
                        key={s.id}
                        label={s.label}
                        size="small"
                        variant={s.skill_type === 'knowledge' ? 'outlined' : 'filled'}
                        color={s.skill_type === 'knowledge' ? 'secondary' : 'default'}
                        title={`Matched term: "${s.matched_term}" | Reuse: ${s.reuse_level} | Type: ${s.skill_type}`}
                      />
                    ))}
                  </Stack>
                </Card>
              </Grid>
            </Grid>
          </Stack>
        ) : (
          <Card sx={{ p: 4, textAlign: 'center' }}>
            <Typography color="text.secondary">Select a resume above and click &ldquo;Run AI Pipeline&rdquo;.</Typography>
          </Card>
        )
      ) : (
        <ModelMetricsTab metrics={metrics} />
      )}
    </Box>
  );
}

function ModelMetricsTab({ metrics }) {
  if (!metrics) {
    return (
      <Card sx={{ p: 4, textAlign: 'center' }}>
        <Typography color="text.secondary">Evaluation metrics are not available yet.</Typography>
      </Card>
    );
  }

  const fullRows = Object.entries(metrics.all_models_full || {});
  const maskedRows = Object.entries(metrics.all_models_masked || {});

  return (
    <Stack spacing={3}>
      <Alert severity="info">
        Split strategy: <strong>{metrics.dataset?.split_strategy}</strong>. Train: {metrics.dataset?.train_rows}, Test: {metrics.dataset?.test_rows}.
        Both full-text and category-masked (leakage-free) results are shown honestly.
      </Alert>

      <Card sx={{ p: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>
          Model Comparison — Full Resume Text (`clean_text_full`)
        </Typography>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ fontWeight: 700 }}>Model</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Accuracy</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Macro Precision</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Macro Recall</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Macro F1</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Weighted F1</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {fullRows.map(([name, m]) => (
                <TableRow key={name}>
                  <TableCell sx={{ fontWeight: name === metrics.primary_model?.algorithm ? 700 : 400 }}>
                    {name} {name === metrics.primary_model?.algorithm && <Chip label="Saved Primary" size="small" color="primary" sx={{ ml: 1 }} />}
                  </TableCell>
                  <TableCell align="right">{(m.accuracy * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.macro_precision * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.macro_recall * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.macro_f1 * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.weighted_f1 * 100).toFixed(2)}%</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      <Card sx={{ p: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>
          Model Comparison — Category-Masked Text (`clean_text_masked` — Leakage Control)
        </Typography>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ fontWeight: 700 }}>Model</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Accuracy</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Macro Precision</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Macro Recall</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Macro F1</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="right">Weighted F1</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {maskedRows.map(([name, m]) => (
                <TableRow key={name}>
                  <TableCell sx={{ fontWeight: name === metrics.masked_model?.algorithm ? 700 : 400 }}>
                    {name} {name === metrics.masked_model?.algorithm && <Chip label="Saved Masked" size="small" color="secondary" sx={{ ml: 1 }} />}
                  </TableCell>
                  <TableCell align="right">{(m.accuracy * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.macro_precision * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.macro_recall * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.macro_f1 * 100).toFixed(2)}%</TableCell>
                  <TableCell align="right">{(m.weighted_f1 * 100).toFixed(2)}%</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>
    </Stack>
  );
}
