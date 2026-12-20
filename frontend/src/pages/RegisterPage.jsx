import React, { useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Container,
  Grid,
  Link,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { Sparkles } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm();

  const passwordVal = watch('password');

  const onSubmit = async (values) => {
    setError('');
    setSubmitting(true);
    try {
      await registerUser(values);
      showToast('Account created successfully!', 'success');
      navigate('/dashboard', { replace: true });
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
            Start analyzing your resume against target job descriptions
          </Typography>
        </Stack>

        <Card sx={{ p: 3.5 }}>
          {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}
          <Box component="form" onSubmit={handleSubmit(onSubmit)} noValidate>
            <Grid container spacing={2}>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="First Name"
                  fullWidth
                  error={Boolean(errors.first_name)}
                  helperText={errors.first_name?.message}
                  {...register('first_name', { required: 'First name is required.' })}
                />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="Last Name"
                  fullWidth
                  error={Boolean(errors.last_name)}
                  helperText={errors.last_name?.message}
                  {...register('last_name', { required: 'Last name is required.' })}
                />
              </Grid>
              <Grid item xs={12}>
                <TextField
                  label="Username"
                  fullWidth
                  error={Boolean(errors.username)}
                  helperText={errors.username?.message}
                  {...register('username', {
                    required: 'Username is required.',
                    minLength: { value: 3, message: 'At least 3 characters required.' },
                    pattern: { value: /^[A-Za-z0-9_.-]+$/, message: 'Letters, numbers, dots, underscores, and hyphens only.' },
                  })}
                />
              </Grid>
              <Grid item xs={12}>
                <TextField
                  label="Email Address"
                  type="email"
                  fullWidth
                  error={Boolean(errors.email)}
                  helperText={errors.email?.message}
                  {...register('email', {
                    required: 'Email is required.',
                    pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address.' },
                  })}
                />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="Password"
                  type="password"
                  fullWidth
                  error={Boolean(errors.password)}
                  helperText={errors.password?.message || 'Min 8 chars, include letter & number'}
                  {...register('password', {
                    required: 'Password is required.',
                    minLength: { value: 8, message: 'At least 8 characters.' },
                    pattern: { value: /^(?=.*[A-Za-z])(?=.*\d).+$/, message: 'Include a letter and a number.' },
                  })}
                />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="Confirm Password"
                  type="password"
                  fullWidth
                  error={Boolean(errors.confirm_password)}
                  helperText={errors.confirm_password?.message}
                  {...register('confirm_password', {
                    required: 'Please confirm your password.',
                    validate: (v) => v === passwordVal || 'Passwords do not match.',
                  })}
                />
              </Grid>
              <Grid item xs={12}>
                <Button type="submit" variant="contained" size="large" fullWidth disabled={submitting}>
                  {submitting ? 'Creating Account...' : 'Create Account'}
                </Button>
              </Grid>
            </Grid>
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
