import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import { Search } from 'lucide-react';
import { extractErrorMessage } from '../services/api';
import { intelligenceService } from '../services/intelligenceService';

const ISCO_MAJOR_OPTIONS = [
  { code: '', label: 'All ISCO Groups' },
  { code: '1', label: '1 — Managers' },
  { code: '2', label: '2 — Professionals' },
  { code: '25', label: '25 — ICT Professionals' },
  { code: '3', label: '3 — Technicians' },
  { code: '35', label: '35 — ICT Technicians' },
  { code: '4', label: '4 — Clerical Support' },
  { code: '5', label: '5 — Service & Sales' },
  { code: '7', label: '7 — Craft & Trades' },
];

export default function ESCOExplorerPage() {
  const [tab, setTab] = useState(0);
  const [status, setStatus] = useState(null);
  const [error, setError] = useState('');

  // Skills search
  const [skillQuery, setSkillQuery] = useState('python');
  const [skillType, setSkillType] = useState('');
  const [skills, setSkills] = useState([]);
  const [loadingSkills, setLoadingSkills] = useState(false);

  // Occupations search
  const [occQuery, setOccQuery] = useState('software');
  const [iscoPrefix, setIscoPrefix] = useState('');
  const [occupations, setOccupations] = useState([]);
  const [loadingOccs, setLoadingOccs] = useState(false);
  const [occDetail, setOccDetail] = useState(null);
  const [detailOpen, setDetailOpen] = useState(false);

  // Category mappings
  const [catMappings, setCatMappings] = useState({});

  const runSkillSearch = async (q = skillQuery, type = skillType) => {
    setLoadingSkills(true);
    setError('');
    try {
      const res = await intelligenceService.searchSkills({
        q,
        skill_type: type || undefined,
        limit: 30,
      });
      setSkills(res.results || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoadingSkills(false);
    }
  };

  const runOccSearch = async (q = occQuery, prefix = iscoPrefix) => {
    setLoadingOccs(true);
    setError('');
    try {
      const res = await intelligenceService.searchOccupations({
        q,
        isco_prefix: prefix || undefined,
        limit: 30,
      });
      setOccupations(res.results || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoadingOccs(false);
    }
  };

  useEffect(() => {
    intelligenceService.status().then(setStatus).catch(() => {});
    intelligenceService.categories().then((d) => setCatMappings(d.mappings || {})).catch(() => {});
    runSkillSearch('python', '');
    runOccSearch('software', '');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const openOccDetail = async (id) => {
    try {
      const data = await intelligenceService.occupationDetail(id);
      setOccDetail(data);
      setDetailOpen(true);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <Box>
      <Typography variant="h4" fontWeight={800} sx={{ mb: 0.5 }}>ESCO v1.0.8 Knowledge Explorer</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
        Browse {status?.esco_skills?.toLocaleString() || '13,485'} standardized skills/knowledge concepts,{' '}
        {status?.esco_occupations?.toLocaleString() || '2,942'} occupations, essential/optional skill links,
        and defensible mappings for all 24 resume categories.
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Tabs value={tab} onChange={(_e, v) => setTab(v)} sx={{ mb: 2.5 }}>
        <Tab label="Skills & Synonyms" />
        <Tab label="Occupations & Skill Profiles" />
        <Tab label="Category → ESCO Mappings" />
      </Tabs>

      {tab === 0 && (
        <Box>
          <Card sx={{ p: 2.5, mb: 2.5 }}>
            <Box component="form" onSubmit={(e) => { e.preventDefault(); runSkillSearch(); }}>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems="center">
                <TextField
                  label="Search ESCO skills or synonyms"
                  size="small"
                  fullWidth
                  value={skillQuery}
                  onChange={(e) => setSkillQuery(e.target.value)}
                  placeholder="e.g., python, machine learning, accounting, nursing..."
                />
                <FormControl size="small" sx={{ minWidth: 190 }}>
                  <InputLabel>Type</InputLabel>
                  <Select label="Type" value={skillType} onChange={(e) => setSkillType(e.target.value)}>
                    <MenuItem value="">All Types</MenuItem>
                    <MenuItem value="skill/competence">Skill / Competence</MenuItem>
                    <MenuItem value="knowledge">Knowledge</MenuItem>
                  </Select>
                </FormControl>
                <Button type="submit" variant="contained" startIcon={<Search size={16} />} sx={{ minWidth: 130 }}>
                  Search
                </Button>
              </Stack>
            </Box>
          </Card>

          {loadingSkills ? (
            <Box sx={{ py: 6, textAlign: 'center' }}><CircularProgress /></Box>
          ) : (
            <Grid container spacing={2}>
              {skills.map((s) => (
                <Grid item xs={12} md={6} key={s.id}>
                  <Card sx={{ p: 2.25, height: '100%' }}>
                    <Stack direction="row" justifyContent="space-between" alignItems="flex-start" sx={{ mb: 0.75 }}>
                      <Typography variant="subtitle1" fontWeight={700} sx={{ textTransform: 'capitalize' }}>
                        {s.label}
                      </Typography>
                      <Stack direction="row" spacing={0.5}>
                        <Chip label={s.skill_type} size="small" color={s.skill_type === 'knowledge' ? 'secondary' : 'primary'} variant="outlined" />
                      </Stack>
                    </Stack>
                    <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
                      Reuse: {s.reuse_level} · Linked to {s.occupation_count} occupation(s)
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1, fontSize: 13 }}>
                      {s.description || 'No description provided.'}
                    </Typography>
                    {s.alt_labels?.length > 0 && (
                      <Box sx={{ mt: 1 }}>
                        <Typography variant="caption" fontWeight={600}>Synonyms: </Typography>
                        <Typography variant="caption" color="text.secondary">{s.alt_labels.join(', ')}</Typography>
                      </Box>
                    )}
                    {s.related_skills?.length > 0 && (
                      <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
                        {s.related_skills.slice(0, 4).map((rs) => (
                          <Chip key={rs.id} label={rs.label} size="small" sx={{ fontSize: 11, bgcolor: '#F1F5F9' }} />
                        ))}
                      </Stack>
                    )}
                  </Card>
                </Grid>
              ))}
            </Grid>
          )}
        </Box>
      )}

      {tab === 1 && (
        <Box>
          <Card sx={{ p: 2.5, mb: 2.5 }}>
            <Box component="form" onSubmit={(e) => { e.preventDefault(); runOccSearch(); }}>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems="center">
                <TextField
                  label="Search ESCO occupations"
                  size="small"
                  fullWidth
                  value={occQuery}
                  onChange={(e) => setOccQuery(e.target.value)}
                  placeholder="e.g., software, data, chef, accountant, nurse..."
                />
                <FormControl size="small" sx={{ minWidth: 210 }}>
                  <InputLabel>ISCO Group</InputLabel>
                  <Select label="ISCO Group" value={iscoPrefix} onChange={(e) => setIscoPrefix(e.target.value)}>
                    {ISCO_MAJOR_OPTIONS.map((o) => (
                      <MenuItem key={o.code} value={o.code}>{o.label}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
                <Button type="submit" variant="contained" startIcon={<Search size={16} />} sx={{ minWidth: 130 }}>
                  Search
                </Button>
              </Stack>
            </Box>
          </Card>

          {loadingOccs ? (
            <Box sx={{ py: 6, textAlign: 'center' }}><CircularProgress /></Box>
          ) : (
            <Grid container spacing={2}>
              {occupations.map((o) => (
                <Grid item xs={12} md={6} key={o.id}>
                  <Card
                    sx={{ p: 2.25, height: '100%', cursor: 'pointer', '&:hover': { borderColor: 'primary.light' } }}
                    onClick={() => openOccDetail(o.id)}
                  >
                    <Stack direction="row" justifyContent="space-between" alignItems="flex-start" sx={{ mb: 0.75 }}>
                      <Box>
                        <Typography variant="subtitle1" fontWeight={700} sx={{ textTransform: 'capitalize' }}>
                          {o.label}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          ISCO {o.isco_group} · {o.isco_major_name}
                        </Typography>
                      </Box>
                      <Chip label={`${o.essential_count} essential`} size="small" color="primary" />
                    </Stack>
                    <Typography variant="body2" color="text.secondary" sx={{ fontSize: 13, mb: 1.25 }}>
                      {o.description}
                    </Typography>
                    <Stack direction="row" spacing={1}>
                      <Chip label={`${o.optional_count} optional skills`} size="small" variant="outlined" />
                      <Button size="small" sx={{ ml: 'auto' }}>View Skill Profile</Button>
                    </Stack>
                  </Card>
                </Grid>
              ))}
            </Grid>
          )}
        </Box>
      )}

      {tab === 2 && (
        <Card sx={{ p: 2.5 }}>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell sx={{ fontWeight: 700 }}>Resume Category</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Mapping Type</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>ISCO Prefixes</TableCell>
                  <TableCell sx={{ fontWeight: 700 }} align="right">Occupations</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Exact ESCO Match</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Rationale</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {Object.values(catMappings).map((m) => (
                  <TableRow key={m.category}>
                    <TableCell sx={{ fontWeight: 600 }}>{m.category}</TableCell>
                    <TableCell>
                      <Chip label={m.mapping_type} size="small" color={m.exact_occupation_match ? 'success' : 'default'} variant="outlined" />
                    </TableCell>
                    <TableCell sx={{ fontFamily: 'monospace', fontSize: 12 }}>{m.isco_prefixes.join(', ')}</TableCell>
                    <TableCell align="right">{m.mapped_occupation_count}</TableCell>
                    <TableCell sx={{ textTransform: 'capitalize' }}>{m.exact_occupation_match?.label || '—'}</TableCell>
                    <TableCell sx={{ fontSize: 12, color: 'text.secondary' }}>{m.note}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Card>
      )}

      {/* Occupation Detail Modal */}
      <Dialog open={detailOpen} onClose={() => setDetailOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle sx={{ fontWeight: 700, textTransform: 'capitalize' }}>
          {occDetail?.label} (ISCO {occDetail?.isco_group})
        </DialogTitle>
        <DialogContent dividers>
          {occDetail && (
            <Stack spacing={2.25}>
              <Typography variant="body2" color="text.secondary">{occDetail.description}</Typography>
              {occDetail.alt_labels?.length > 0 && (
                <Typography variant="caption" color="text.secondary">
                  <strong>Alternative titles:</strong> {occDetail.alt_labels.join(', ')}
                </Typography>
              )}
              <Divider />
              <Box>
                <Typography variant="subtitle2" fontWeight={700} color="primary" sx={{ mb: 1 }}>
                  Essential Skills & Knowledge ({occDetail.essential_skills?.length || 0})
                </Typography>
                <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                  {(occDetail.essential_skills || []).map((s) => (
                    <Chip key={s.id} label={s.label} size="small" sx={{ bgcolor: '#EEF2FF', color: '#3730A3' }} />
                  ))}
                </Stack>
              </Box>
              <Box>
                <Typography variant="subtitle2" fontWeight={700} color="secondary" sx={{ mb: 1 }}>
                  Optional Skills & Knowledge ({occDetail.optional_skills?.length || 0})
                </Typography>
                <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                  {(occDetail.optional_skills || []).map((s) => (
                    <Chip key={s.id} label={s.label} size="small" variant="outlined" />
                  ))}
                </Stack>
              </Box>
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDetailOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
