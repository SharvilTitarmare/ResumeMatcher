import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Grid,
  IconButton,
  Stack,
  Tooltip,
  Typography,
} from '@mui/material';
import { Bookmark, Trash2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { careerService } from '../services/careerService';

export default function SavedOccupationsPage() {
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        setItems(await careerService.listSaved());
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleRemove = async (id, name) => {
    try {
      await careerService.removeSaved(id);
      setItems((prev) => prev.filter((x) => x.id !== id));
      showToast(`Removed "${name}".`, 'info');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  if (loading) return <Box sx={{ py: 10, textAlign: 'center' }}><CircularProgress /></Box>;

  return (
    <Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} spacing={2} sx={{ mb: 3 }}>
        <Box>
          <Typography variant="h4" fontWeight={800}>Saved Occupations</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Your bookmarked ESCO target occupations persisted in your account.
          </Typography>
        </Box>
        <Button variant="contained" onClick={() => navigate('/career')}>Discover More</Button>
      </Stack>

      {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}

      {items.length === 0 ? (
        <Card sx={{ p: 5, textAlign: 'center' }}>
          <Bookmark size={36} color="#4338CA" />
          <Typography variant="h6" fontWeight={700} sx={{ mt: 1.5, mb: 0.75 }}>No Saved Occupations Yet</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
            Browse personalized ESCO recommendations and bookmark roles you want to target.
          </Typography>
          <Button variant="contained" onClick={() => navigate('/career')}>Explore Recommendations</Button>
        </Card>
      ) : (
        <Grid container spacing={2.5}>
          {items.map((occ) => (
            <Grid item xs={12} md={6} key={occ.id}>
              <Card sx={{ p: 2.5, height: '100%' }}>
                <Stack direction="row" justifyContent="space-between" alignItems="flex-start" sx={{ mb: 1 }}>
                  <Box>
                    <Typography variant="h6" fontWeight={700} sx={{ textTransform: 'capitalize' }}>
                      {occ.occupation_name}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      ISCO {occ.isco_group || 'N/A'} · Saved {new Date(occ.saved_at).toLocaleDateString()}
                    </Typography>
                  </Box>
                  <Tooltip title="Remove saved occupation">
                    <IconButton size="small" color="error" onClick={() => handleRemove(occ.id, occ.occupation_name)}>
                      <Trash2 size={18} />
                    </IconButton>
                  </Tooltip>
                </Stack>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5, fontSize: 13 }}>
                  {occ.description || 'No description saved.'}
                </Typography>
                {(occ.required_skills?.length || 0) > 0 && (
                  <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap>
                    {occ.required_skills.slice(0, 10).map((sk, idx) => (
                      <Chip key={`${sk}-${idx}`} label={sk} size="small" variant="outlined" />
                    ))}
                  </Stack>
                )}
              </Card>
            </Grid>
          ))}
        </Grid>
      )}
    </Box>
  );
}
