import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Grid,
  LinearProgress,
  Stack,
  Typography,
} from '@mui/material';
import { Bookmark, BookmarkCheck, UploadCloud } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { careerService } from '../services/careerService';

export default function CareerRecommendationsPage() {
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [savingId, setSavingId] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await careerService.recommendations(10);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleToggleSave = async (occ) => {
    setSavingId(occ.id);
    try {
      if (occ.is_saved) {
        const savedList = await careerService.listSaved();
        const found = savedList.find((s) => s.esco_occupation_id === occ.id);
        if (found) await careerService.removeSaved(found.id);
        setData((prev) => ({
          ...prev,
          recommendations: prev.recommendations.map((r) => (r.id === occ.id ? { ...r, is_saved: false } : r)),
        }));
        showToast(`Removed "${occ.label}" from saved occupations.`, 'info');
      } else {
        await careerService.save({
          occupation_name: occ.label,
          esco_occupation_id: occ.id,
          isco_group: occ.isco_group,
          description: occ.description,
          required_skills: [
            ...(occ.matched_essential_skills || []).map((s) => s.label),
            ...(occ.missing_essential_skills || []).map((s) => s.label),
          ],
        });
        setData((prev) => ({
          ...prev,
          recommendations: prev.recommendations.map((r) => (r.id === occ.id ? { ...r, is_saved: true } : r)),
        }));
        showToast(`Saved "${occ.label}"!`, 'success');
      }
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setSavingId(null);
    }
  };

  if (loading) return <Box sx={{ py: 10, textAlign: 'center' }}><CircularProgress /></Box>;

  const recs = data?.recommendations || [];

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} spacing={2} sx={{ mb: 2.5 }}>
        <Box>
          <Typography variant="h4" fontWeight={800}>Career Recommendations</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Personalized ESCO occupations computed from your saved profile skills, preferences, and latest resume.
          </Typography>
        </Box>
        <Button variant="outlined" onClick={() => navigate('/saved-occupations')}>View Saved Occupations</Button>
      </Stack>

      {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}
      {data?.disclaimer && <Alert severity="info" sx={{ mb: 2.5 }}>{data.disclaimer}</Alert>}

      {/* Suggested Skills to Learn */}
      {(data?.suggested_skills_to_learn?.length || 0) > 0 && (
        <Card sx={{ p: 2.5, mb: 3 }}>
          <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>
            Top Suggested Skills to Learn (across your top matches)
          </Typography>
          <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
            {data.suggested_skills_to_learn.map((item) => (
              <Chip
                key={item.skill}
                label={`${item.skill} (${item.recommended_by_count}×)`}
                size="small"
                color="warning"
                variant="outlined"
                onClick={() => navigate('/recommendations')}
                clickable
              />
            ))}
          </Stack>
        </Card>
      )}

      {recs.length === 0 ? (
        <Card sx={{ p: 5, textAlign: 'center' }}>
          <UploadCloud size={38} color="#4338CA" />
          <Typography variant="h6" fontWeight={700} sx={{ mt: 1.5, mb: 0.75 }}>
            Add Skills or Upload a Resume to Unlock Recommendations
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
            We match your profile technical skills and uploaded resume text against 2,942 ESCO v1.0.8 occupations.
          </Typography>
          <Stack direction="row" spacing={1.5} justifyContent="center">
            <Button variant="outlined" onClick={() => navigate('/skills')}>Add Profile Skills</Button>
            <Button variant="contained" onClick={() => navigate('/resumes')}>Upload Resume</Button>
          </Stack>
        </Card>
      ) : (
        <Grid container spacing={2.5}>
          {recs.map((occ) => (
            <Grid item xs={12} md={6} key={occ.id}>
              <Card sx={{ p: 2.5, height: '100%', display: 'flex', flexDirection: 'column' }}>
                <Stack direction="row" justifyContent="space-between" alignItems="flex-start" sx={{ mb: 1 }}>
                  <Box sx={{ pr: 1 }}>
                    <Typography variant="h6" fontWeight={700} sx={{ textTransform: 'capitalize', lineHeight: 1.25 }}>
                      {occ.label}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      ISCO {occ.isco_group} · {occ.isco_major_name}
                    </Typography>
                  </Box>
                  <Button
                    size="small"
                    variant={occ.is_saved ? 'contained' : 'outlined'}
                    color={occ.is_saved ? 'success' : 'primary'}
                    disabled={savingId === occ.id}
                    startIcon={occ.is_saved ? <BookmarkCheck size={15} /> : <Bookmark size={15} />}
                    onClick={() => handleToggleSave(occ)}
                  >
                    {occ.is_saved ? 'Saved' : 'Save'}
                  </Button>
                </Stack>

                <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5, fontSize: 13 }}>
                  {occ.description}
                </Typography>

                <Stack direction="row" spacing={2} sx={{ mb: 1.5 }}>
                  <Box sx={{ flex: 1 }}>
                    <Typography variant="caption" fontWeight={600} color="text.secondary">
                      Alignment: {occ.alignment_score}% · Essential {occ.matched_essential_count}/{occ.total_essential_count}
                    </Typography>
                    <LinearProgress variant="determinate" value={occ.essential_coverage_pct} sx={{ height: 7, borderRadius: 4, mt: 0.4 }} />
                  </Box>
                </Stack>

                {occ.matched_essential_skills?.length > 0 && (
                  <Box sx={{ mb: 1 }}>
                    <Typography variant="caption" fontWeight={700} sx={{ color: '#065F46' }}>Possessed Skills:</Typography>
                    <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap sx={{ mt: 0.4 }}>
                      {occ.matched_essential_skills.slice(0, 6).map((s) => (
                        <Chip key={s.id} label={s.label} size="small" sx={{ bgcolor: '#D1FAE5', color: '#065F46', fontSize: 11 }} />
                      ))}
                    </Stack>
                  </Box>
                )}

                {occ.missing_essential_skills?.length > 0 && (
                  <Box sx={{ mt: 'auto', pt: 0.5 }}>
                    <Typography variant="caption" fontWeight={700} sx={{ color: '#991B1B' }}>Missing Essential Skills:</Typography>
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
    </Box>
  );
}
