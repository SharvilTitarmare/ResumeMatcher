import React, { useState } from 'react';
import { Alert, Box, Button, Card, Container, Link, Stack, TextField, Typography } from '@mui/material';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { authService } from '../services/authService';
import { extractErrorMessage } from '../services/api';

export default function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);
    if (!email.trim()) {
      setError('Please enter your email address.');
      return;
    }
    setLoading(true);
    try {
      const data = await authService.forgotPassword(email.trim());
      setResult(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box className="sm-hero-bg" sx={{ minHeight: '100vh', display: 'flex', alignItems: 'center', py: 6 }}>
      <Container maxWidth="xs">
        <Card sx={{ p: 3.5 }}>
          <Typography variant="h5" fontWeight={700} sx={{ mb: 1 }}>Forgot Password</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
            Enter your registered email to request a password reset token.
          </Typography>
          {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
          {result && (
            <Alert severity="success" sx={{ mb: 2 }}>
              <Typography variant="body2">{result.message}</Typography>
              {result.dev_reset_token && (
                <Box sx={{ mt: 1 }}>
                  <Typography variant="caption" display="block" fontWeight={600}>
                    Development reset token:
                  </Typography>
                  <Typography variant="caption" sx={{ wordBreak: 'break-all', fontFamily: 'monospace' }}>
                    {result.dev_reset_token}
                  </Typography>
                  <Button
                    size="small"
                    sx={{ mt: 1 }}
                    onClick={() => navigate(`/reset-password?token=${encodeURIComponent(result.dev_reset_token)}`)}
                  >
                    Use Token Now
                  </Button>
                </Box>
              )}
            </Alert>
          )}
          <Box component="form" onSubmit={handleSubmit}>
            <Stack spacing={2}>
              <TextField
                label="Email Address"
                type="email"
                fullWidth
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <Button type="submit" variant="contained" size="large" fullWidth disabled={loading}>
                {loading ? 'Submitting...' : 'Request Reset Token'}
              </Button>
            </Stack>
          </Box>
          <Typography variant="body2" textAlign="center" sx={{ mt: 2.5 }}>
            <Link component={RouterLink} to="/login" fontWeight={600}>Back to Sign In</Link>
          </Typography>
        </Card>
      </Container>
    </Box>
  );
}
