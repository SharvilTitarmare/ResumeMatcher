import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  FormControlLabel,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import { Download, LogOut, Plus, Trash2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { accountService } from '../services/accountService';
import { extractErrorMessage } from '../services/api';
import { authService } from '../services/authService';
import { profileService } from '../services/profileService';
import { resumeService } from '../services/resumeService';

function TagList({ label, placeholder, items, onChange }) {
  const [draft, setDraft] = useState('');
  const add = () => {
    const v = draft.trim();
    if (!v) return;
    if (!items.some((x) => x.toLowerCase() === v.toLowerCase())) onChange([...items, v]);
    setDraft('');
  };
  return (
    <Box>
      <Stack direction="row" spacing={1}>
        <TextField size="small" fullWidth label={label} placeholder={placeholder} value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add(); } }} />
        <Button variant="outlined" onClick={add} startIcon={<Plus size={15} />}>Add</Button>
      </Stack>
      <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
        {items.map((x) => <Chip key={x} label={x} size="small" onDelete={() => onChange(items.filter((i) => i !== x))} />)}
      </Stack>
    </Box>
  );
}

export default function SettingsPage() {
  const { user, refreshUser, clearLocalSession, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  // Account name / email / password
  const [fullName, setFullName] = useState('');
  const [emailForm, setEmailForm] = useState({ new_email: '', current_password: '' });
  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '', confirm_password: '' });
  const [pwError, setPwError] = useState('');

  // Preferences
  const [roles, setRoles] = useState([]);
  const [locations, setLocations] = useState([]);
  const [interests, setInterests] = useState([]);
  const [workMode, setWorkMode] = useState('hybrid');
  const [notifUpdates, setNotifUpdates] = useState(true);
  const [notifAlerts, setNotifAlerts] = useState(true);

  // Privacy / resumes / delete account
  const [resumes, setResumes] = useState([]);
  const [dataDialogOpen, setDataDialogOpen] = useState(false);
  const [exportedData, setExportedData] = useState(null);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState('');
  const [deleteConfirmText, setDeleteConfirmText] = useState('');
  const [deleteError, setDeleteError] = useState('');

  useEffect(() => {
    setFullName(user?.full_name || '');
    setEmailForm((p) => ({ ...p, new_email: user?.email || '' }));
    profileService.get().then((b) => {
      setRoles(b.preferences?.preferred_job_roles || []);
      setLocations(b.preferences?.preferred_locations || []);
      setInterests(b.preferences?.career_interests || []);
      setWorkMode(b.preferences?.preferred_work_mode || 'hybrid');
      setNotifUpdates(b.preferences?.notification_preferences?.email_updates ?? true);
      setNotifAlerts(b.preferences?.notification_preferences?.analysis_alerts ?? true);
    }).catch(() => {});
    resumeService.list().then(setResumes).catch(() => {});
  }, [user]);

  const handleSaveName = async () => {
    try {
      await authService.updateProfile({ full_name: fullName.trim() });
      await refreshUser();
      showToast('Name updated.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const handleChangeEmail = async (e) => {
    e.preventDefault();
    try {
      await accountService.changeEmail(emailForm);
      setEmailForm((p) => ({ ...p, current_password: '' }));
      await refreshUser();
      showToast('Email updated successfully.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setPwError('');
    if (pwForm.new_password !== pwForm.confirm_password) {
      setPwError('New password and confirmation do not match.');
      return;
    }
    try {
      await accountService.changePassword(pwForm);
      setPwForm({ current_password: '', new_password: '', confirm_password: '' });
      showToast('Password updated successfully.', 'success');
    } catch (err) {
      setPwError(extractErrorMessage(err));
    }
  };

  const handleSavePreferences = async () => {
    try {
      await profileService.updatePreferences({
        preferred_job_roles: roles,
        preferred_locations: locations,
        preferred_work_mode: workMode,
        career_interests: interests,
        notification_preferences: {
          email_updates: notifUpdates,
          analysis_alerts: notifAlerts,
        },
      });
      showToast('Preferences saved to database.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const handleViewMyData = async () => {
    try {
      const data = await profileService.exportData();
      setExportedData(data);
      setDataDialogOpen(true);
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const handleDownloadJson = () => {
    if (!exportedData) return;
    const blob = new Blob([JSON.stringify(exportedData, null, 2)], { type: 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'skillmatch_my_data.json';
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleDeleteResume = async (id, name) => {
    try {
      await resumeService.remove(id);
      setResumes((prev) => prev.filter((r) => r.id !== id));
      showToast(`Deleted "${name}".`, 'info');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const handleDeleteAccount = async () => {
    setDeleteError('');
    try {
      await accountService.deleteAccount({ password: deletePassword, confirm_text: deleteConfirmText });
      clearLocalSession();
      showToast('Your account and all files have been permanently deleted.', 'info');
      navigate('/', { replace: true });
    } catch (err) {
      setDeleteError(extractErrorMessage(err));
    }
  };

  return (
    <Box maxWidth={920}>
      <Typography variant="h4" fontWeight={800} sx={{ mb: 0.5 }}>Settings & Privacy</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Account created: {user?.created_at ? new Date(user.created_at).toLocaleString() : '—'} · All settings persist in the local database.
      </Typography>

      {/* Account Settings */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Account Settings</Typography>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 3 }} maxWidth={520}>
          <TextField label="Full Name" size="small" fullWidth value={fullName} onChange={(e) => setFullName(e.target.value)} />
          <Button variant="contained" onClick={handleSaveName} sx={{ minWidth: 130 }}>Update Name</Button>
        </Stack>

        <Divider sx={{ my: 2.5 }} />
        <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1.5 }}>Change Email</Typography>
        <Box component="form" onSubmit={handleChangeEmail}>
          <Grid container spacing={2} maxWidth={680}>
            <Grid item xs={12} sm={6}>
              <TextField label="New Email" type="email" size="small" fullWidth required value={emailForm.new_email} onChange={(e) => setEmailForm({ ...emailForm, new_email: e.target.value })} />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField label="Current Password" type="password" size="small" fullWidth required value={emailForm.current_password} onChange={(e) => setEmailForm({ ...emailForm, current_password: e.target.value })} />
            </Grid>
            <Grid item xs={12}>
              <Button type="submit" variant="outlined">Update Email</Button>
            </Grid>
          </Grid>
        </Box>

        <Divider sx={{ my: 2.5 }} />
        <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1.5 }}>Change Password</Typography>
        {pwError && <Alert severity="error" sx={{ mb: 2 }}>{pwError}</Alert>}
        <Box component="form" onSubmit={handleChangePassword}>
          <Stack spacing={2} maxWidth={440}>
            <TextField label="Current Password" type="password" size="small" required value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} />
            <TextField label="New Password" type="password" size="small" required helperText="Min 8 chars, include letter & number" value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} />
            <TextField label="Confirm New Password" type="password" size="small" required value={pwForm.confirm_password} onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })} />
            <Box><Button type="submit" variant="outlined">Change Password</Button></Box>
          </Stack>
        </Box>
      </Card>

      {/* Preferences */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>Career & Notification Preferences</Typography>
        <Stack spacing={2.5}>
          <TagList label="Preferred Job Roles" placeholder="e.g., Data Engineer" items={roles} onChange={setRoles} />
          <TagList label="Preferred Locations" placeholder="e.g., Remote, Mumbai" items={locations} onChange={setLocations} />
          <TagList label="Career Interests" placeholder="e.g., NLP, Cloud" items={interests} onChange={setInterests} />
          <FormControl size="small" sx={{ maxWidth: 260 }}>
            <InputLabel>Preferred Work Mode</InputLabel>
            <Select label="Preferred Work Mode" value={workMode} onChange={(e) => setWorkMode(e.target.value)}>
              <MenuItem value="remote">Remote</MenuItem>
              <MenuItem value="hybrid">Hybrid</MenuItem>
              <MenuItem value="onsite">On-site</MenuItem>
              <MenuItem value="any">Any</MenuItem>
            </Select>
          </FormControl>
          <Stack>
            <FormControlLabel control={<Switch checked={notifUpdates} onChange={(e) => setNotifUpdates(e.target.checked)} />} label="Email updates preference" />
            <FormControlLabel control={<Switch checked={notifAlerts} onChange={(e) => setNotifAlerts(e.target.checked)} />} label="Analysis completion alerts preference" />
          </Stack>
          <Box><Button variant="contained" onClick={handleSavePreferences}>Save Preferences</Button></Box>
        </Stack>
      </Card>

      {/* Privacy & Account Management */}
      <Card sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 1.5 }}>Privacy & Personal Data</Typography>
        <Stack direction="row" spacing={1.5} sx={{ mb: 2.5 }} flexWrap="wrap" useFlexGap>
          <Button variant="outlined" startIcon={<Download size={16} />} onClick={handleViewMyData}>
            View / Export My Data
          </Button>
          <Button variant="outlined" startIcon={<LogOut size={16} />} onClick={async () => { await logout(); navigate('/login'); }}>
            Logout
          </Button>
        </Stack>

        {resumes.length > 0 && (
          <Box sx={{ mb: 2.5 }}>
            <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>Manage Stored Resumes ({resumes.length})</Typography>
            <Stack spacing={1}>
              {resumes.map((r) => (
                <Stack key={r.id} direction="row" justifyContent="space-between" alignItems="center" sx={{ p: 1.25, borderRadius: 2, border: '1px solid #E2E8F0' }}>
                  <Typography variant="body2">{r.filename} ({r.file_type})</Typography>
                  <Button size="small" color="error" startIcon={<Trash2 size={14} />} onClick={() => handleDeleteResume(r.id, r.filename)}>
                    Delete
                  </Button>
                </Stack>
              ))}
            </Stack>
          </Box>
        )}

        <Divider sx={{ my: 2 }} />
        <Box sx={{ p: 2, borderRadius: 2, bgcolor: '#FEF2F2', border: '1px solid #FECACA' }}>
          <Typography variant="subtitle1" fontWeight={700} color="error.dark" sx={{ mb: 0.5 }}>
            Danger Zone — Delete Account Permanently
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
            This permanently deletes your account, profile, saved occupations, analyses, and uploaded resume files from disk.
          </Typography>
          <Button variant="contained" color="error" startIcon={<Trash2 size={16} />} onClick={() => setDeleteDialogOpen(true)}>
            Delete Account Permanently
          </Button>
        </Box>
      </Card>

      {/* Export Data Modal */}
      <Dialog open={dataDialogOpen} onClose={() => setDataDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>My Stored Personal Data</DialogTitle>
        <DialogContent dividers>
          <Box component="pre" sx={{ fontSize: 12, maxHeight: 400, overflow: 'auto', bgcolor: '#F8FAFC', p: 2, borderRadius: 2 }}>
            {JSON.stringify(exportedData, null, 2)}
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleDownloadJson} startIcon={<Download size={16} />}>Download JSON</Button>
          <Button variant="contained" onClick={() => setDataDialogOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>

      {/* Delete Account Confirm Modal */}
      <Dialog open={deleteDialogOpen} onClose={() => setDeleteDialogOpen(false)} maxWidth="xs" fullWidth>
        <DialogTitle sx={{ fontWeight: 700, color: 'error.dark' }}>Confirm Account Deletion</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Type <strong>DELETE</strong> and enter your password to permanently erase your account and all files.
          </Typography>
          {deleteError && <Alert severity="error" sx={{ mb: 2 }}>{deleteError}</Alert>}
          <Stack spacing={2}>
            <TextField label='Type "DELETE"' size="small" fullWidth value={deleteConfirmText} onChange={(e) => setDeleteConfirmText(e.target.value)} />
            <TextField label="Current Password" type="password" size="small" fullWidth value={deletePassword} onChange={(e) => setDeletePassword(e.target.value)} />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteDialogOpen(false)}>Cancel</Button>
          <Button variant="contained" color="error" onClick={handleDeleteAccount}>Permanently Delete</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
