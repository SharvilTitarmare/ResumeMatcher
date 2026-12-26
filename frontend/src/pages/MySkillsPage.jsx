import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Grid,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { BookOpen, Plus } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { intelligenceService } from '../services/intelligenceService';
import { profileService } from '../services/profileService';
import { resumeService } from '../services/resumeService';

export default function MySkillsPage() {
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [profileSkills, setProfileSkills] = useState([]);
  const [resumeSkills, setResumeSkills] = useState([]);
  const [escoSkills, setEscoSkills] = useState([]);
  const [draftSkill, setDraftSkill] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError('');
      try {
        const [prof, resumes, analyses] = await Promise.all([
          profileService.get(),
          resumeService.list(),
          intelligenceService.listAnalyses(),
        ]);
        setProfileSkills(prof.profile?.technical_skills || []);

        const seen = new Map();
        resumes.forEach((r) => {
          (r.extracted_skills || []).forEach((s) => {
            if (s?.name && !seen.has(s.name)) {
              seen.set(s.name, s);
            }
          });
        });
        setResumeSkills(Array.from(seen.values()));

        if (analyses.length > 0) {
          const latest = await intelligenceService.getAnalysis(analyses[0].id);
          setEscoSkills(latest.esco_skills || []);
        }
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const persistSkills = async (nextSkills, msg) => {
    setSaving(true);
    try {
      await profileService.update({ technical_skills: nextSkills });
      setProfileSkills(nextSkills);
      showToast(msg, 'success');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleAdd = (e) => {
    e.preventDefault();
    const val = draftSkill.trim();
    if (!val) return;
    if (profileSkills.some((s) => s.toLowerCase() === val.toLowerCase())) {
      showToast('That skill is already on your profile.', 'info');
      return;
    }
    setDraftSkill('');
    persistSkills([...profileSkills, val], `Added "${val}" to your skills.`);
  };

  const handleRemove = (skill) => {
    persistSkills(profileSkills.filter((s) => s !== skill), `Removed "${skill}".`);
  };

  if (loading) return <Box sx={{ py: 10, textAlign: 'center' }}><CircularProgress /></Box>;

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} spacing={2} sx={{ mb: 3 }}>
        <Box>
          <Typography variant="h4" fontWeight={800}>My Skills</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Manage your saved profile skills and inspect everything extracted from your uploaded resumes and ESCO.
          </Typography>
        </Box>
        <Button variant="outlined" startIcon={<BookOpen size={16} />} onClick={() => navigate('/recommendations')}>
          Explore Learning Resources
        </Button>
      </Stack>

      {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}

      {/* Profile skills manager */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 1 }}>Saved Profile Skills ({profileSkills.length})</Typography>
        <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 2 }}>
          These skills are saved in the database and directly combined with your resumes to personalize Career Recommendations.
        </Typography>
        <Box component="form" onSubmit={handleAdd} sx={{ mb: 2 }}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.25} maxWidth={520}>
            <TextField
              size="small"
              fullWidth
              label="Add a skill"
              placeholder="e.g., Python, PostgreSQL, Docker, Communication"
              value={draftSkill}
              onChange={(e) => setDraftSkill(e.target.value)}
            />
            <Button type="submit" variant="contained" disabled={saving} startIcon={<Plus size={16} />} sx={{ minWidth: 110 }}>
              Add
            </Button>
          </Stack>
        </Box>
        {profileSkills.length === 0 ? (
          <Typography variant="body2" color="text.secondary">No profile skills added yet.</Typography>
        ) : (
          <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
            {profileSkills.map((sk) => (
              <Chip key={sk} label={sk} color="primary" onDelete={() => handleRemove(sk)} />
            ))}
          </Stack>
        )}
      </Card>

      <Grid container spacing={2.5}>
        <Grid item xs={12} md={6}>
          <Card sx={{ p: 3, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>
              Extracted from Resumes ({resumeSkills.length})
            </Typography>
            {resumeSkills.length === 0 ? (
              <Typography variant="body2" color="text.secondary">Upload a resume to extract curated skills.</Typography>
            ) : (
              <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                {resumeSkills.map((s) => (
                  <Chip key={s.name} label={`${s.name} (${s.category})`} size="small" sx={{ bgcolor: '#EEF2FF', color: '#3730A3' }} />
                ))}
              </Stack>
            )}
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ p: 3, height: '100%' }}>
            <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>
              Standardized ESCO Skills ({escoSkills.length})
            </Typography>
            {escoSkills.length === 0 ? (
              <Typography variant="body2" color="text.secondary">
                Run <strong>Analyze Resume</strong> to map your resume against ESCO v1.0.8 skills.
              </Typography>
            ) : (
              <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                {escoSkills.map((s) => (
                  <Chip
                    key={s.id}
                    label={s.label}
                    size="small"
                    variant={s.skill_type === 'knowledge' ? 'outlined' : 'filled'}
                    color={s.skill_type === 'knowledge' ? 'secondary' : 'default'}
                  />
                ))}
              </Stack>
            )}
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
