import React, { useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Checkbox,
  Container,
  FormControlLabel,
  FormHelperText,
  IconButton,
  InputAdornment,
  LinearProgress,
  Link,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { Eye, EyeOff, Sparkles } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';

function computeStrength(pw = '') {
  let score = 0;
  if (pw.length >= 8) score += 25;
  if (/[A-Z]/.test(pw)) score += 20;
  if (/[a-z]/.test(pw)) score += 15;
  if (/\d/.test(pw)) score += 20;
  if (/[^A-Za-z0-9]/.test(pw)) score += 20;
  const label = score >= 80 ? 'Strong' : score >= 55 ? 'Medium' : pw ? 'Weak' : '';
  const color = score >= 80 ? 'success' : score >= 55 ? 'warning' : 'error';
  return { score, label, color };
}

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [showPw, setShowPw] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [termsAccepted, setTermsAccepted] = useState(false);
  const [termsError, setTermsError] = useState('');

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm();

  const passwordVal = watch('password') || '';
  const strength = useMemo(() => computeStrength(passwordVal), [passwordVal]);

  const onSubmit = async (values) => {
    setError('');
    setTermsError('');
    if (!termsAccepted) {
      setTermsError('Please accept the Terms & Conditions to create your account.');
      return;
    }
    setSubmitting(true);
    try {
      await registerUser({
        full_name: values.full_name.trim(),
        email: values.email.trim(),
        password: values.password,
        confirm_password: values.confirm_password,
        terms_accepted: true,
      });
      showToast('Account created! Let’s personalize your profile.', 'success');
      navigate('/onboarding', { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, 'Registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Box className="sm-hero-bg" sx={{ minHeight: '100vh', display: 'flex', alignItems: 'center', py: 6 }}>
      <Container maxWidth="sm">
        <Stack alignItems="center" spacing={1} sx={{ mb: 3, cursor: 'pointer' }} onClick={() => navigate('/')}>
          <Box
            sx={{
              width: 44,
              height: 44,
              borderRadius: 3,
              background: 'linear-gradient(135deg, #4338CA 0%, #7C3AED 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
            }}
          >
            <Sparkles size={22} />
          </Box>
          <Typography variant="h5" fontWeight={800}>
            Create your Skill<span style={{ color: '#6D28D9' }}>Match</span> account
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Save your resumes, AI analyses, skills, and personalized career recommendations
          </Typography>
        </Stack>

        <Card sx={{ p: { xs: 3, sm: 4 } }}>
          {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}
          <Box component="form" onSubmit={handleSubmit(onSubmit)} noValidate>
            <Stack spacing={2.25}>
              <TextField
                label="Full Name"
                fullWidth
                placeholder="e.g., Priya Sharma"
                error={Boolean(errors.full_name)}
                helperText={errors.full_name?.message}
                {...register('full_name', {
                  required: 'Full name is required.',
                  minLength: { value: 2, message: 'Enter at least 2 characters.' },
                })}
              />

              <TextField
                label="Email Address"
                type="email"
                fullWidth
                autoComplete="email"
                error={Boolean(errors.email)}
                helperText={errors.email?.message}
                {...register('email', {
                  required: 'Email is required.',
                  pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address.' },
                })}
              />

              <Box>
                <TextField
                  label="Password"
                  type={showPw ? 'text' : 'password'}
                  fullWidth
                  autoComplete="new-password"
                  error={Boolean(errors.password)}
                  helperText={errors.password?.message || 'Min 8 characters, include a letter and a number'}
                  InputProps={{
                    endAdornment: (
                      <InputAdornment position="end">
                        <IconButton onClick={() => setShowPw((v) => !v)} edge="end" aria-label="toggle password visibility">
                          {showPw ? <EyeOff size={18} /> : <Eye size={18} />}
                        </IconButton>
                      </InputAdornment>
                    ),
                  }}
                  {...register('password', {
                    required: 'Password is required.',
                    minLength: { value: 8, message: 'At least 8 characters.' },
                    pattern: { value: /^(?=.*[A-Za-z])(?=.*\d).+$/, message: 'Include at least one letter and one number.' },
                  })}
                />
                {passwordVal && (
                  <Box sx={{ mt: 1 }}>
                    <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.4 }}>
                      <Typography variant="caption" color="text.secondary">Password strength</Typography>
                      <Typography variant="caption" fontWeight={700} color={`${strength.color}.main`}>
                        {strength.label}
                      </Typography>
                    </Stack>
                    <LinearProgress variant="determinate" value={strength.score} color={strength.color} sx={{ height: 6, borderRadius: 3 }} />
                  </Box>
                )}
              </Box>

              <TextField
                label="Confirm Password"
                type={showConfirm ? 'text' : 'password'}
                fullWidth
                autoComplete="new-password"
                error={Boolean(errors.confirm_password)}
                helperText={errors.confirm_password?.message}
                InputProps={{
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton onClick={() => setShowConfirm((v) => !v)} edge="end" aria-label="toggle confirm password visibility">
                        {showConfirm ? <EyeOff size={18} /> : <Eye size={18} />}
                      </IconButton>
                    </InputAdornment>
                  ),
                }}
                {...register('confirm_password', {
                  required: 'Please confirm your password.',
                  validate: (v) => v === passwordVal || 'Passwords do not match.',
                })}
              />

              <Box>
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={termsAccepted}
                      onChange={(e) => {
                        setTermsAccepted(e.target.checked);
                        if (e.target.checked) setTermsError('');
                      }}
                    />
                  }
                  label={
                    <Typography variant="body2" color="text.secondary">
                      I agree to the local Terms & Conditions and acknowledge that my data is stored securely in the local database.
                    </Typography>
                  }
                />
                {termsError && <FormHelperText error>{termsError}</FormHelperText>}
              </Box>

              <Button type="submit" variant="contained" size="large" fullWidth disabled={submitting}>
                {submitting ? 'Creating Account...' : 'Register'}
              </Button>
            </Stack>
          </Box>

          <Typography variant="body2" color="text.secondary" textAlign="center" sx={{ mt: 3 }}>
            Already have an account?{' '}
            <Link component={RouterLink} to="/login" fontWeight={600}>
              Sign in
            </Link>
          </Typography>
        </Card>
      </Container>
    </Box>
  );
}
