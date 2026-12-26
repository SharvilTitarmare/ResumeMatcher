import React, { useEffect, useRef, useState } from 'react';
import {
  Alert,
  Avatar,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  FormControl,
  Grid,
  InputLabel,
  LinearProgress,
  MenuItem,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { Camera, Plus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { profileService } from '../services/profileService';

function ChipEditor({ label, placeholder, values, onChange }) {
  const [draft, setDraft] = useState('');
  const add = () => {
    const v = draft.trim();
    if (!v) return;
    if (!values.some((x) => x.toLowerCase() === v.toLowerCase())) {
      onChange([...values, v]);
    }
    setDraft('');
  };
  return (
    <Box>
      <Stack direction="row" spacing={1}>
        <TextField
          size="small"
          fullWidth
          label={label}
          placeholder={placeholder}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              add();
            }
          }}
        />
        <Button variant="outlined" onClick={add} startIcon={<Plus size={15} />}>Add</Button>
      </Stack>
      <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
        {values.map((item) => (
          <Chip key={item} label={item} size="small" color="primary" variant="outlined" onDelete={() => onChange(values.filter((x) => x !== item))} />
        ))}
      </Stack>
    </Box>
  );
}

export default function ProfilePage() {
  const { user, avatarUrl, loadAvatar, refreshUser } = useAuth();
  const { showToast } = useToast();
  const fileRef = useRef(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [error, setError] = useState('');
  const [completion, setCompletion] = useState({ percentage: 0, missing_fields: [] });

  const [form, setForm] = useState({
    full_name: '',
    phone: '',
    location: '',
    professional_summary: '',
    education: '',
    college: '',
    degree: '',
    specialization: '',
    graduation_year: '',
    experience_level: '',
    technical_skills: [],
    preferred_roles: [],
    career_interests: [],
    linkedin_url: '',
    github_url: '',
    portfolio_url: '',
  });

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const bundle = await profileService.get();
        setForm({
          full_name: bundle.user?.full_name || '',
          phone: bundle.profile?.phone || '',
          location: bundle.profile?.location || '',
          professional_summary: bundle.profile?.professional_summary || '',
          education: bundle.profile?.education || '',
          college: bundle.profile?.college || '',
          degree: bundle.profile?.degree || '',
          specialization: bundle.profile?.specialization || '',
          graduation_year: bundle.profile?.graduation_year ?? '',
          experience_level: bundle.profile?.experience_level || '',
          technical_skills: bundle.profile?.technical_skills || [],
          preferred_roles: bundle.profile?.preferred_roles || [],
          career_interests: bundle.profile?.career_interests || [],
          linkedin_url: bundle.profile?.linkedin_url || '',
          github_url: bundle.profile?.github_url || '',
          portfolio_url: bundle.profile?.portfolio_url || '',
        });
        setCompletion(bundle.profile_completion || { percentage: 0, missing_fields: [] });
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleAvatarChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingAvatar(true);
    try {
      const res = await profileService.uploadAvatar(file);
      await loadAvatar(res.profile_picture);
      await refreshUser();
      showToast('Profile picture updated!', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setUploadingAvatar(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const payload = {
        ...form,
        graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
      };
      const updated = await profileService.update(payload);
      setCompletion(updated.profile_completion || completion);
      await refreshUser();
      showToast('Profile saved permanently to the database!', 'success');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <Box sx={{ py: 10, textAlign: 'center' }}><CircularProgress /></Box>;

  const initials = `${user?.first_name?.[0] || ''}${user?.last_name?.[0] || ''}`.toUpperCase() || 'U';

  return (
    <Box maxWidth={1020}>
      <Typography variant="h4" fontWeight={800} sx={{ mb: 0.5 }}>My Profile</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        All changes are saved directly to your account in the database and personalize your recommendations.
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}

      <Grid container spacing={3}>
        {/* Left Avatar & Completion card */}
        <Grid item xs={12} md={4}>
          <Card sx={{ p: 3, textAlign: 'center' }}>
            <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={handleAvatarChange} />
            <Box sx={{ position: 'relative', display: 'inline-block', mb: 1.5 }}>
              <Avatar src={avatarUrl || undefined} sx={{ width: 92, height: 92, bgcolor: 'primary.main', fontSize: 32, fontWeight: 700 }}>
                {initials}
              </Avatar>
              <Button
                size="small"
                variant="contained"
                onClick={() => fileRef.current?.click()}
                disabled={uploadingAvatar}
                startIcon={<Camera size={14} />}
                sx={{ mt: 1.5, display: 'inline-flex' }}
              >
                {uploadingAvatar ? 'Uploading...' : 'Change Photo'}
              </Button>
            </Box>
            <Typography variant="h6" fontWeight={700}>{form.full_name || user?.full_name}</Typography>
            <Typography variant="body2" color="text.secondary">{user?.email}</Typography>
            <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.5 }}>
              Member since {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}
            </Typography>

            <Box sx={{ mt: 3, textAlign: 'left' }}>
              <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.5 }}>
                <Typography variant="caption" fontWeight={700}>Profile Completion</Typography>
                <Typography variant="caption" fontWeight={700} color="primary.main">{completion.percentage}%</Typography>
              </Stack>
              <LinearProgress variant="determinate" value={completion.percentage} sx={{ height: 8, borderRadius: 4, mb: 1 }} />
              {completion.missing_fields?.length > 0 && (
                <Typography variant="caption" color="text.secondary">
                  Missing: {completion.missing_fields.slice(0, 4).join(', ')}
                  {completion.missing_fields.length > 4 ? ` +${completion.missing_fields.length - 4} more` : ''}
                </Typography>
              )}
            </Box>
          </Card>
        </Grid>

        {/* Right Edit Form */}
        <Grid item xs={12} md={8}>
          <Card sx={{ p: 3 }}>
            <Box component="form" onSubmit={handleSave}>
              <Stack spacing={2.5}>
                <Typography variant="h6" fontWeight={700}>Personal Information</Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12} sm={6}>
                    <TextField label="Full Name" fullWidth required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <TextField label="Phone Number" fullWidth value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <TextField label="Location" fullWidth placeholder="City, Country" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <FormControl fullWidth>
                      <InputLabel>Experience Level</InputLabel>
                      <Select label="Experience Level" value={form.experience_level} onChange={(e) => setForm({ ...form, experience_level: e.target.value })}>
                        <MenuItem value="">Not specified</MenuItem>
                        <MenuItem value="Student / Fresher">Student / Fresher</MenuItem>
                        <MenuItem value="Entry-level (0-2 yrs)">Entry-level (0–2 yrs)</MenuItem>
                        <MenuItem value="Mid-level (2-5 yrs)">Mid-level (2–5 yrs)</MenuItem>
                        <MenuItem value="Senior (5+ yrs)">Senior (5+ yrs)</MenuItem>
                      </Select>
                    </FormControl>
                  </Grid>
                  <Grid item xs={12}>
                    <TextField label="Professional Summary" fullWidth multiline minRows={3} value={form.professional_summary} onChange={(e) => setForm({ ...form, professional_summary: e.target.value })} />
                  </Grid>
                </Grid>

                <Typography variant="h6" fontWeight={700}>Education</Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12} sm={6}>
                    <TextField label="Education" fullWidth placeholder="e.g., Bachelor's" value={form.education} onChange={(e) => setForm({ ...form, education: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <TextField label="Degree" fullWidth placeholder="e.g., B.Tech" value={form.degree} onChange={(e) => setForm({ ...form, degree: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <TextField label="Specialization" fullWidth placeholder="e.g., Computer Science" value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <TextField label="Graduation Year" type="number" fullWidth inputProps={{ min: 1950, max: 2040 }} value={form.graduation_year} onChange={(e) => setForm({ ...form, graduation_year: e.target.value })} />
                  </Grid>
                  <Grid item xs={12}>
                    <TextField label="College / University" fullWidth value={form.college} onChange={(e) => setForm({ ...form, college: e.target.value })} />
                  </Grid>
                </Grid>

                <Typography variant="h6" fontWeight={700}>Skills & Career Targets</Typography>
                <ChipEditor label="Technical Skills" placeholder="Type skill and press Enter" values={form.technical_skills} onChange={(v) => setForm({ ...form, technical_skills: v })} />
                <ChipEditor label="Preferred Roles" placeholder="e.g., Backend Developer" values={form.preferred_roles} onChange={(v) => setForm({ ...form, preferred_roles: v })} />
                <ChipEditor label="Career Interests" placeholder="e.g., Machine Learning" values={form.career_interests} onChange={(v) => setForm({ ...form, career_interests: v })} />

                <Typography variant="h6" fontWeight={700}>Links</Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12} sm={4}>
                    <TextField label="LinkedIn URL" fullWidth value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={4}>
                    <TextField label="GitHub URL" fullWidth value={form.github_url} onChange={(e) => setForm({ ...form, github_url: e.target.value })} />
                  </Grid>
                  <Grid item xs={12} sm={4}>
                    <TextField label="Portfolio URL" fullWidth value={form.portfolio_url} onChange={(e) => setForm({ ...form, portfolio_url: e.target.value })} />
                  </Grid>
                </Grid>

                <Box>
                  <Button type="submit" variant="contained" size="large" disabled={saving}>
                    {saving ? 'Saving Profile...' : 'Save Profile'}
                  </Button>
                </Box>
              </Stack>
            </Box>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
