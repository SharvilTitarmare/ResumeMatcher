import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Checkbox,
  FormControl,
  FormControlLabel,
  FormGroup,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import { LogOut } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { authService } from '../services/authService';

const PROVIDERS = [
  'Official Documentation',
  'FreeCodeCamp',
  'Coursera',
  'Udemy',
  'YouTube',
  'AWS Skill Builder',
  'Microsoft Learn',
  'Google Cloud Skills Boost',
];

export default function SettingsPage() {
  const { user, setUser, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [emailNotifications, setEmailNotifications] = useState(true);
  const [targetRole, setTargetRole] = useState('');
  const [difficultyLevel, setDifficultyLevel] = useState('intermediate');
  const [weeklyHours, setWeeklyHours] = useState(5);
  const [preferredProviders, setPreferredProviders] = useState(['Official Documentation', 'FreeCodeCamp', 'Coursera', 'YouTube']);
  const [savingPrefs, setSavingPrefs] = useState(false);

  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '', confirm_password: '' });
  const [pwError, setPwError] = useState('');
  const [savingPw, setSavingPw] = useState(false);

  useEffect(() => {
    if (user) {
      setEmailNotifications(Boolean(user.email_notifications));
      const lp = user.learning_preferences || {};
      setTargetRole(lp.target_role || '');
      setDifficultyLevel(lp.difficulty_level || 'intermediate');
      setWeeklyHours(lp.weekly_hours || 5);
      setPreferredProviders(lp.preferred_providers || ['Official Documentation', 'FreeCodeCamp', 'Coursera', 'YouTube']);
    }
  }, [user]);

  const toggleProvider = (provider) => {
    setPreferredProviders((prev) =>
      prev.includes(provider) ? prev.filter((p) => p !== provider) : [...prev, provider]
    );
  };

  const handleSavePreferences = async () => {
    setSavingPrefs(true);
    try {
      const updated = await authService.updateSettings({
        email_notifications: emailNotifications,
        learning_preferences: {
          target_role: targetRole,
          difficulty_level: difficultyLevel,
          weekly_hours: Number(weeklyHours) || 5,
          preferred_providers: preferredProviders,
        },
      });
      setUser(updated);
      showToast('Preferences saved to your account.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setSavingPrefs(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwError('');
    if (pwForm.new_password !== pwForm.confirm_password) {
      setPwError('New password and confirmation do not match.');
      return;
    }
    setSavingPw(true);
    try {
      await authService.changePassword(pwForm);
      setPwForm({ current_password: '', new_password: '', confirm_password: '' });
      showToast('Password changed successfully.', 'success');
    } catch (err) {
      setPwError(extractErrorMessage(err));
    } finally {
      setSavingPw(false);
    }
  };

  return (
    <Box maxWidth={860}>
      <Typography variant="h4" fontWeight={800} sx={{ mb: 0.5 }}>Settings</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        All preferences and security settings are persisted directly to the backend database.
      </Typography>

      {/* Preferences Card */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>
          Notifications & Learning Preferences
        </Typography>
        <Stack spacing={2.5}>
          <FormControlLabel
            control={
              <Switch
                checked={emailNotifications}
                onChange={(e) => setEmailNotifications(e.target.checked)}
              />
            }
            label="Enable email notification preferences"
          />
          <Grid container spacing={2}>
            <Grid item xs={12} sm={5}>
              <TextField
                label="Target Role"
                fullWidth
                placeholder="e.g., Backend Python Engineer"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <FormControl fullWidth>
                <InputLabel>Difficulty Level</InputLabel>
                <Select
                  label="Difficulty Level"
                  value={difficultyLevel}
                  onChange={(e) => setDifficultyLevel(e.target.value)}
                >
                  <MenuItem value="beginner">Beginner</MenuItem>
                  <MenuItem value="intermediate">Intermediate</MenuItem>
                  <MenuItem value="advanced">Advanced</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={3}>
              <TextField
                label="Weekly Study Hours"
                type="number"
                fullWidth
                inputProps={{ min: 1, max: 60 }}
                value={weeklyHours}
                onChange={(e) => setWeeklyHours(e.target.value)}
              />
            </Grid>
          </Grid>

          <Box>
            <Typography variant="subtitle2" fontWeight={600} sx={{ mb: 1 }}>
              Preferred Learning Providers (prioritized in recommendations)
            </Typography>
            <FormGroup row>
              {PROVIDERS.map((p) => (
                <FormControlLabel
                  key={p}
                  control={
                    <Checkbox
                      checked={preferredProviders.includes(p)}
                      onChange={() => toggleProvider(p)}
                    />
                  }
                  label={p}
                />
              ))}
            </FormGroup>
          </Box>

          <Box>
            <Button variant="contained" onClick={handleSavePreferences} disabled={savingPrefs}>
              {savingPrefs ? 'Saving...' : 'Save Preferences'}
            </Button>
          </Box>
        </Stack>
      </Card>

      {/* Password Change */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Account Security — Change Password</Typography>
        {pwError && <Alert severity="error" sx={{ mb: 2 }}>{pwError}</Alert>}
        <Box component="form" onSubmit={handlePasswordChange}>
          <Stack spacing={2} maxWidth={440}>
            <TextField
              label="Current Password"
              type="password"
              required
              value={pwForm.current_password}
              onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
            />
            <TextField
              label="New Password"
              type="password"
              required
              helperText="Min 8 characters, include letter and number"
              value={pwForm.new_password}
              onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
            />
            <TextField
              label="Confirm New Password"
              type="password"
              required
              value={pwForm.confirm_password}
              onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
            />
            <Box>
              <Button type="submit" variant="contained" disabled={savingPw}>
                {savingPw ? 'Updating...' : 'Update Password'}
              </Button>
            </Box>
          </Stack>
        </Box>
      </Card>

      <Card sx={{ p: 3 }}>
        <Stack direction="row" justifyContent="space-between" alignItems="center">
          <Box>
            <Typography variant="h6" fontWeight={700}>Session</Typography>
            <Typography variant="body2" color="text.secondary">Sign out of your SkillMatch session on this device.</Typography>
          </Box>
          <Button
            variant="outlined"
            color="error"
            startIcon={<LogOut size={16} />}
            onClick={() => { logout(); navigate('/login'); }}
          >
            Log Out
          </Button>
        </Stack>
      </Card>
    </Box>
  );
}
