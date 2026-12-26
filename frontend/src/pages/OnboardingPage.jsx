import React, { useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  Container,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Step,
  StepLabel,
  Stepper,
  TextField,
  Typography,
} from '@mui/material';
import { Plus, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { profileService } from '../services/profileService';

const STEPS = ['Education & Background', 'Skills & Roles', 'Preferences & Links'];

function TagInput({ label, placeholder, items, onChange }) {
  const [draft, setDraft] = useState('');
  const add = () => {
    const val = draft.trim();
    if (!val) return;
    if (!items.some((x) => x.toLowerCase() === val.toLowerCase())) {
      onChange([...items, val]);
    }
    setDraft('');
  };
  return (
    <Box>
      <Stack direction="row" spacing={1}>
        <TextField
          label={label}
          placeholder={placeholder}
          size="small"
          fullWidth
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              add();
            }
          }}
        />
        <Button variant="outlined" onClick={add} startIcon={<Plus size={16} />} sx={{ minWidth: 92 }}>
          Add
        </Button>
      </Stack>
      <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
        {items.map((item) => (
          <Chip key={item} label={item} size="small" color="primary" variant="outlined" onDelete={() => onChange(items.filter((x) => x !== item))} />
        ))}
      </Stack>
    </Box>
  );
}

export default function OnboardingPage() {
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [activeStep, setActiveStep] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    education: '',
    college: '',
    degree: '',
    graduation_year: '',
    experience_level: 'Student / Fresher',
    technical_skills: [],
    preferred_roles: [],
    career_interests: [],
    preferred_locations: [],
    preferred_work_mode: 'hybrid',
    linkedin_url: '',
    github_url: '',
  });

  const handleFinish = async (skipped = false) => {
    setSaving(true);
    setError('');
    try {
      await profileService.onboarding({
        ...form,
        graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
        skipped,
      });
      await refreshUser();
      showToast(skipped ? 'You can complete your profile anytime under My Profile.' : 'Profile setup saved!', 'success');
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Box className="sm-hero-bg" sx={{ minHeight: '100vh', py: 6 }}>
      <Container maxWidth="md">
        <Stack alignItems="center" spacing={1} sx={{ mb: 3 }}>
          <Box sx={{ width: 44, height: 44, borderRadius: 3, background: 'linear-gradient(135deg, #4338CA 0%, #7C3AED 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff' }}>
            <Sparkles size={22} />
          </Box>
          <Typography variant="h4" fontWeight={800}>Welcome to SkillMatch AI</Typography>
          <Typography variant="body2" color="text.secondary">
            Tell us a bit about your background so we can personalize your career intelligence. All steps are optional.
          </Typography>
        </Stack>

        <Card sx={{ p: { xs: 2.5, sm: 4 } }}>
          <Stepper activeStep={activeStep} alternativeLabel sx={{ mb: 4 }}>
            {STEPS.map((lbl) => (
              <Step key={lbl}><StepLabel>{lbl}</StepLabel></Step>
            ))}
          </Stepper>

          {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}

          {activeStep === 0 && (
            <Grid container spacing={2.25}>
              <Grid item xs={12} sm={6}>
                <TextField label="Full Name" fullWidth value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
              </Grid>
              <Grid item xs={12} sm={6}>
                <FormControl fullWidth>
                  <InputLabel>Experience Level</InputLabel>
                  <Select label="Experience Level" value={form.experience_level} onChange={(e) => setForm({ ...form, experience_level: e.target.value })}>
                    <MenuItem value="Student / Fresher">Student / Fresher</MenuItem>
                    <MenuItem value="Entry-level (0-2 yrs)">Entry-level (0–2 yrs)</MenuItem>
                    <MenuItem value="Mid-level (2-5 yrs)">Mid-level (2–5 yrs)</MenuItem>
                    <MenuItem value="Senior (5+ yrs)">Senior (5+ yrs)</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField label="Education Level" fullWidth placeholder="e.g., Bachelor's" value={form.education} onChange={(e) => setForm({ ...form, education: e.target.value })} />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField label="Degree" fullWidth placeholder="e.g., B.Tech Computer Science" value={form.degree} onChange={(e) => setForm({ ...form, degree: e.target.value })} />
              </Grid>
              <Grid item xs={12} sm={8}>
                <TextField label="College / University" fullWidth value={form.college} onChange={(e) => setForm({ ...form, college: e.target.value })} />
              </Grid>
              <Grid item xs={12} sm={4}>
                <TextField label="Graduation Year" type="number" fullWidth placeholder="2026" inputProps={{ min: 1950, max: 2040 }} value={form.graduation_year} onChange={(e) => setForm({ ...form, graduation_year: e.target.value })} />
              </Grid>
            </Grid>
          )}

          {activeStep === 1 && (
            <Stack spacing={3}>
              <TagInput
                label="Technical Skills"
                placeholder="Type a skill (e.g., Python, SQL, React) and press Enter"
                items={form.technical_skills}
                onChange={(v) => setForm({ ...form, technical_skills: v })}
              />
              <TagInput
                label="Preferred Job Roles"
                placeholder="e.g., Software Developer, Data Analyst"
                items={form.preferred_roles}
                onChange={(v) => setForm({ ...form, preferred_roles: v })}
              />
              <TagInput
                label="Career Interests"
                placeholder="e.g., Artificial Intelligence, Backend Engineering"
                items={form.career_interests}
                onChange={(v) => setForm({ ...form, career_interests: v })}
              />
            </Stack>
          )}

          {activeStep === 2 && (
            <Stack spacing={2.5}>
              <TagInput
                label="Preferred Work Locations"
                placeholder="e.g., Bengaluru, Remote, London"
                items={form.preferred_locations}
                onChange={(v) => setForm({ ...form, preferred_locations: v })}
              />
              <FormControl fullWidth>
                <InputLabel>Preferred Work Mode</InputLabel>
                <Select label="Preferred Work Mode" value={form.preferred_work_mode} onChange={(e) => setForm({ ...form, preferred_work_mode: e.target.value })}>
                  <MenuItem value="remote">Remote</MenuItem>
                  <MenuItem value="hybrid">Hybrid</MenuItem>
                  <MenuItem value="onsite">On-site</MenuItem>
                  <MenuItem value="any">Any</MenuItem>
                </Select>
              </FormControl>
              <TextField label="LinkedIn URL (optional)" fullWidth placeholder="https://linkedin.com/in/..." value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} />
              <TextField label="GitHub URL (optional)" fullWidth placeholder="https://github.com/..." value={form.github_url} onChange={(e) => setForm({ ...form, github_url: e.target.value })} />
            </Stack>
          )}

          <Stack direction="row" justifyContent="space-between" sx={{ mt: 4 }}>
            <Button variant="text" onClick={() => handleFinish(true)} disabled={saving}>
              Skip for now
            </Button>
            <Stack direction="row" spacing={1.25}>
              {activeStep > 0 && (
                <Button variant="outlined" onClick={() => setActiveStep((s) => s - 1)} disabled={saving}>
                  Back
                </Button>
              )}
              {activeStep < STEPS.length - 1 ? (
                <Button variant="contained" onClick={() => setActiveStep((s) => s + 1)}>
                  Next
                </Button>
              ) : (
                <Button variant="contained" onClick={() => handleFinish(false)} disabled={saving}>
                  {saving ? 'Saving...' : 'Complete Setup'}
                </Button>
              )}
            </Stack>
          </Stack>
        </Card>
      </Container>
    </Box>
  );
}
