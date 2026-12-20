import React, { useCallback, useEffect, useState } from 'react';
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
  MenuItem,
  Select,
  Slider,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import { ExternalLink, RefreshCw, Search } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { recommendationService } from '../services/recommendationService';

export default function RecommendationsPage() {
  const [params] = useSearchParams();
  const analysisId = params.get('analysisId') || undefined;
  const { showToast } = useToast();

  const [tab, setTab] = useState(0);
  const [recs, setRecs] = useState([]);
  const [roadmap, setRoadmap] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [searchSkill, setSearchSkill] = useState('');
  const [skillSearchResult, setSkillSearchResult] = useState(null);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const q = analysisId ? { analysis_id: analysisId } : {};
      const [list, rm] = await Promise.all([
        recommendationService.list(q),
        recommendationService.roadmap(q),
      ]);
      setRecs(list);
      setRoadmap(rm.phases || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [analysisId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleGenerateLatest = async () => {
    setGenerating(true);
    try {
      const created = await recommendationService.generate(
        analysisId ? { analysis_id: Number(analysisId) } : {}
      );
      showToast(`Generated ${created.length} new learning resource(s).`, 'success');
      await loadData();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleSearchSkill = async (e) => {
    e.preventDefault();
    if (!searchSkill.trim()) return;
    try {
      const data = await recommendationService.bySkill(searchSkill.trim());
      setSkillSearchResult(data);
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const handleProgressChange = async (recId, status, pct) => {
    try {
      const updated = await recommendationService.updateProgress(recId, {
        status,
        progress_percentage: pct,
      });
      setRecs((prev) => prev.map((r) => (r.id === recId ? { ...r, progress: updated } : r)));
      // Keep roadmap progress synced
      setRoadmap((prev) =>
        prev.map((phase) => ({
          ...phase,
          resources: phase.resources.map((res) =>
            res.id === recId
              ? { ...res, status: updated.status, progress_percentage: updated.progress_percentage }
              : res
          ),
        }))
      );
      showToast('Progress saved.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  return (
    <Box>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        justifyContent="space-between"
        alignItems={{ xs: 'flex-start', sm: 'center' }}
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Box>
          <Typography variant="h4" fontWeight={800}>Learning Recommendations</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Official documentation and provider search links for your missing skills. Prices, durations, and ratings
            are omitted unless verified from a live provider API.
          </Typography>
        </Box>
        <Button
          variant="contained"
          startIcon={<RefreshCw size={16} />}
          disabled={generating}
          onClick={handleGenerateLatest}
        >
          {generating ? 'Generating...' : 'Refresh Recommendations'}
        </Button>
      </Stack>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      {/* Quick Skill Lookup */}
      <Card sx={{ p: 2.5, mb: 3 }}>
        <Box component="form" onSubmit={handleSearchSkill}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems="center">
            <TextField
              label="Look up resources for any skill"
              placeholder="e.g., Docker, PostgreSQL, FastAPI, React"
              fullWidth
              size="small"
              value={searchSkill}
              onChange={(e) => setSearchSkill(e.target.value)}
            />
            <Button type="submit" variant="outlined" startIcon={<Search size={16} />} sx={{ minWidth: 140 }}>
              Find Links
            </Button>
          </Stack>
        </Box>
        {skillSearchResult && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>
              Resources for &ldquo;{skillSearchResult.skill_name}&rdquo;
            </Typography>
            <Grid container spacing={1.5}>
              {skillSearchResult.resources.map((res, idx) => (
                <Grid item xs={12} sm={6} md={4} key={idx}>
                  <Card variant="outlined" sx={{ p: 1.75 }}>
                    <Typography variant="caption" color="primary" fontWeight={700}>{res.provider}</Typography>
                    <Typography variant="body2" fontWeight={600} sx={{ mb: 0.5 }}>{res.course_title}</Typography>
                    <Button size="small" endIcon={<ExternalLink size={13} />} href={res.course_url} target="_blank" rel="noopener noreferrer">
                      Open Link
                    </Button>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </Box>
        )}
      </Card>

      <Tabs value={tab} onChange={(_e, v) => setTab(v)} sx={{ mb: 2.5 }}>
        <Tab label={`All Resources (${recs.length})`} />
        <Tab label={`Structured Roadmap (${roadmap.length} Phases)`} />
      </Tabs>

      {loading ? (
        <Box sx={{ py: 8, textAlign: 'center' }}><CircularProgress /></Box>
      ) : recs.length === 0 ? (
        <Card sx={{ p: 4, textAlign: 'center' }}>
          <Typography color="text.secondary">
            No saved recommendations yet. Run a job analysis that detects missing skills to populate resources automatically.
          </Typography>
        </Card>
      ) : tab === 0 ? (
        <Grid container spacing={2.5}>
          {recs.map((rec) => {
            const status = rec.progress?.status || 'not_started';
            const pct = rec.progress?.progress_percentage ?? 0;
            return (
              <Grid item xs={12} md={6} key={rec.id}>
                <Card sx={{ p: 2.5, height: '100%', display: 'flex', flexDirection: 'column' }}>
                  <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Chip label={rec.skill_name} size="small" color="primary" />
                      <Chip label={`Phase ${rec.phase}`} size="small" variant="outlined" />
                    </Stack>
                    <Typography variant="caption" fontWeight={600} color="text.secondary">
                      {rec.provider}
                    </Typography>
                  </Stack>
                  <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 0.5 }}>
                    {rec.course_title}
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2, flexGrow: 1 }}>
                    {rec.description}
                  </Typography>

                  <Divider sx={{ mb: 1.5 }} />
                  <Stack direction="row" spacing={2} alignItems="center" sx={{ mb: 1.5 }}>
                    <FormControl size="small" sx={{ minWidth: 145 }}>
                      <InputLabel>Status</InputLabel>
                      <Select
                        label="Status"
                        value={status}
                        onChange={(e) => {
                          const s = e.target.value;
                          const nextPct = s === 'completed' ? 100 : s === 'not_started' ? 0 : Math.max(pct, 25);
                          handleProgressChange(rec.id, s, nextPct);
                        }}
                      >
                        <MenuItem value="not_started">Not Started</MenuItem>
                        <MenuItem value="in_progress">In Progress</MenuItem>
                        <MenuItem value="completed">Completed</MenuItem>
                      </Select>
                    </FormControl>
                    <Box sx={{ flexGrow: 1 }}>
                      <Typography variant="caption" color="text.secondary">Progress: {pct}%</Typography>
                      <Slider
                        size="small"
                        value={pct}
                        step={5}
                        min={0}
                        max={100}
                        onChange={(_e, val) => {
                          setRecs((prev) =>
                            prev.map((item) =>
                              item.id === rec.id
                                ? { ...item, progress: { ...(item.progress || {}), status, progress_percentage: val } }
                                : item
                            )
                          );
                        }}
                        onChangeCommitted={(_e, val) => {
                          const nextStatus = val === 100 ? 'completed' : val === 0 ? 'not_started' : 'in_progress';
                          handleProgressChange(rec.id, nextStatus, val);
                        }}
                      />
                    </Box>
                  </Stack>

                  <Button
                    variant="outlined"
                    size="small"
                    endIcon={<ExternalLink size={14} />}
                    href={rec.course_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    sx={{ alignSelf: 'flex-start' }}
                  >
                    Open Resource
                  </Button>
                </Card>
              </Grid>
            );
          })}
        </Grid>
      ) : (
        <Stack spacing={2.5}>
          {roadmap.map((phase) => (
            <Card key={phase.phase} sx={{ p: 3 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.5 }} flexWrap="wrap" useFlexGap>
                <Typography variant="h6" fontWeight={700} color="primary">{phase.title}</Typography>
                <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                  {phase.skills.map((sk) => <Chip key={sk} label={sk} size="small" />)}
                </Stack>
              </Stack>
              <Grid container spacing={1.5}>
                {phase.resources.map((res) => (
                  <Grid item xs={12} sm={6} md={4} key={res.id}>
                    <Card variant="outlined" sx={{ p: 1.75 }}>
                      <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.5 }}>
                        <Typography variant="caption" fontWeight={700} color="text.secondary">{res.provider}</Typography>
                        <Chip
                          label={`${res.progress_percentage}%`}
                          size="small"
                          color={res.status === 'completed' ? 'success' : res.status === 'in_progress' ? 'warning' : 'default'}
                        />
                      </Stack>
                      <Typography variant="body2" fontWeight={600} sx={{ mb: 0.75 }}>{res.course_title}</Typography>
                      <Button size="small" endIcon={<ExternalLink size={13} />} href={res.course_url} target="_blank" rel="noopener noreferrer">
                        Study
                      </Button>
                    </Card>
                  </Grid>
                ))}
              </Grid>
            </Card>
          ))}
        </Stack>
      )}
    </Box>
  );
}
