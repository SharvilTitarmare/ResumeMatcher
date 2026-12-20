import React from 'react';
import { Box, CircularProgress, Typography } from '@mui/material';

export function getScoreColor(score) {
  if (score >= 80) return '#059669';
  if (score >= 60) return '#4338CA';
  if (score >= 40) return '#D97706';
  return '#DC2626';
}

export default function ScoreCircle({ value = 0, size = 156, label = 'Match' }) {
  const safeVal = Math.max(0, Math.min(100, Number(value) || 0));
  const color = getScoreColor(safeVal);

  return (
    <Box sx={{ position: 'relative', display: 'inline-flex', width: size, height: size }}>
      <CircularProgress
        variant="determinate"
        value={100}
        size={size}
        thickness={4.5}
        sx={{ color: '#E2E8F0', position: 'absolute', left: 0, top: 0 }}
      />
      <CircularProgress
        variant="determinate"
        value={safeVal}
        size={size}
        thickness={4.5}
        sx={{ color, position: 'absolute', left: 0, top: 0 }}
      />
      <Box
        sx={{
          inset: 0,
          position: 'absolute',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <Typography variant="h4" fontWeight={800} sx={{ color, lineHeight: 1 }}>
          {safeVal.toFixed(1)}%
        </Typography>
        <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, fontWeight: 600 }}>
          {label}
        </Typography>
      </Box>
    </Box>
  );
}
