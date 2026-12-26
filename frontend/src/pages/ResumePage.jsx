import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Checkbox,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Grid,
  IconButton,
  LinearProgress,
  Stack,
  Tooltip,
  Typography,
} from '@mui/material';
import { BrainCircuit, Download, Eye, FileText, RefreshCw, ScanSearch, Trash2, UploadCloud } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { extractErrorMessage } from '../services/api';
import { intelligenceService } from '../services/intelligenceService';
import { resumeService } from '../services/resumeService';

const ALLOWED_EXTS = ['.pdf', '.docx', '.txt'];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

export default function ResumePage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const fileInputRef = useRef(null);

  const [resumes, setResumes] = useState([]);
  const [aiHistory, setAiHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadPct, setUploadPct] = useState(0);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState('');
  const [dupWarning, setDupWarning] = useState('');
  const [selectedResume, setSelectedResume] = useState(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [reprocessingId, setReprocessingId] = useState(null);
  const [compareIds, setCompareIds] = useState([]);
  const [compareOpen, setCompareOpen] = useState(false);
  const [compareData, setCompareData] = useState(null);
  const [comparing, setComparing] = useState(false);

  const fetchResumes = useCallback(async () => {
    setLoading(true);
    try {
      const [data, hist] = await Promise.all([resumeService.list(), intelligenceService.listAnalyses()]);
      setResumes(data);
      setAiHistory(hist);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load resumes.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchResumes();
  }, [fetchResumes]);

  const validateAndUpload = async (file) => {
    setError('');
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!ALLOWED_EXTS.some((ext) => lower.endsWith(ext))) {
      setError('Unsupported file format. Please upload a PDF, DOCX, or TXT resume.');
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      setError('File size exceeds the 10 MB limit.');
      return;
    }
    setUploading(true);
    setUploadPct(0);
    try {
      const created = await resumeService.upload(file, (evt) => {
        if (evt.total) setUploadPct(Math.round((evt.loaded * 100) / evt.total));
      });
      setDupWarning(created.duplicate_warning || '');
      showToast(`Uploaded and parsed "${created.filename}" (${created.extracted_skills.length} skills found).`, 'success');
      await fetchResumes();
    } catch (err) {
      setError(extractErrorMessage(err, 'Resume upload failed.'));
    } finally {
      setUploading(false);
      setUploadPct(0);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndUpload(e.dataTransfer.files[0]);
    }
  };

  const handlePreview = async (id) => {
    try {
      const detail = await resumeService.get(id);
      setSelectedResume(detail);
      setPreviewOpen(true);
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const handleReprocess = async (id) => {
    setReprocessingId(id);
    try {
      const updated = await resumeService.reprocess(id);
      showToast(`Reprocessed "${updated.filename}" (${updated.extracted_skills.length} skills extracted).`, 'success');
      await fetchResumes();
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setReprocessingId(null);
    }
  };

  const handleDelete = async (id, filename) => {
    try {
      await resumeService.remove(id);
      showToast(`Deleted "${filename}".`, 'info');
      setResumes((prev) => prev.filter((r) => r.id !== id));
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  const toggleCompareId = (e, id) => {
    e.stopPropagation();
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  const handleOpenCompare = async () => {
    if (compareIds.length !== 2) return;
    setComparing(true);
    try {
      const [a, b] = await Promise.all([
        intelligenceService.getAnalysis(compareIds[0]),
        intelligenceService.getAnalysis(compareIds[1]),
      ]);
      const skillsA = new Set((a.esco_skills || []).map((s) => s.label));
      const skillsB = new Set((b.esco_skills || []).map((s) => s.label));
      setCompareData({
        a,
        b,
        shared: [...skillsA].filter((s) => skillsB.has(s)),
        onlyA: [...skillsA].filter((s) => !skillsB.has(s)),
        onlyB: [...skillsB].filter((s) => !skillsA.has(s)),
      });
      setCompareOpen(true);
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setComparing(false);
    }
  };

  const formatSize = (bytes) => {
    if (!bytes) return '0 KB';
    return bytes >= 1024 * 1024 ? `${(bytes / (1024 * 1024)).toFixed(2)} MB` : `${(bytes / 1024).toFixed(1)} KB`;
  };

  return (
    <Box>
      <Typography variant="h4" fontWeight={800} sx={{ mb: 0.5 }}>Resume Management</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Upload PDF, DOCX, or TXT resumes. Extracted skills and sections are stored securely in your account.
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 2.5 }} onClose={() => setError('')}>{error}</Alert>}
      {dupWarning && <Alert severity="warning" sx={{ mb: 2.5 }} onClose={() => setDupWarning('')}>{dupWarning}</Alert>}

      {/* Drop Zone */}
      <Card
        onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        sx={{
          p: { xs: 3.5, md: 5 },
          mb: 4,
          textAlign: 'center',
          border: '2px dashed',
          borderColor: dragActive ? 'primary.main' : '#CBD5E1',
          bgcolor: dragActive ? '#EEF2FF' : '#FFFFFF',
          transition: 'all 0.2s ease',
        }}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          hidden
          onChange={(e) => validateAndUpload(e.target.files?.[0])}
        />
        <Box
          sx={{
            width: 58,
            height: 58,
            borderRadius: '50%',
            bgcolor: '#EEF2FF',
            color: 'primary.main',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            mx: 'auto',
            mb: 2,
          }}
        >
          <UploadCloud size={28} />
        </Box>
        <Typography variant="h6" fontWeight={700} sx={{ mb: 0.5 }}>
          Drag and drop your resume here
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
          Supports PDF, DOCX, and TXT files up to 10 MB
        </Typography>
        <Button
          variant="contained"
          disabled={uploading}
          onClick={() => fileInputRef.current?.click()}
        >
          {uploading ? 'Processing Resume...' : 'Browse File'}
        </Button>

        {uploading && (
          <Box sx={{ maxWidth: 360, mx: 'auto', mt: 2.5 }}>
            <LinearProgress variant={uploadPct > 0 && uploadPct < 100 ? 'determinate' : 'indeterminate'} value={uploadPct} sx={{ borderRadius: 4, height: 8 }} />
            <Typography variant="caption" color="text.secondary" sx={{ mt: 0.75, display: 'block' }}>
              {uploadPct < 100 ? `Uploading... ${uploadPct}%` : 'Extracting text, sections, and skills...'}
            </Typography>
          </Box>
        )}
      </Card>

      {/* Resumes List */}
      <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>
        Your Uploaded Resumes ({resumes.length})
      </Typography>

      {loading ? (
        <Box sx={{ textAlign: 'center', py: 6 }}><CircularProgress /></Box>
      ) : resumes.length === 0 ? (
        <Card sx={{ p: 4, textAlign: 'center' }}>
          <Typography color="text.secondary">
            You haven&apos;t uploaded any resumes yet. Use the upload area above to add your first resume.
          </Typography>
        </Card>
      ) : (
        <Grid container spacing={2.5}>
          {resumes.map((r) => (
            <Grid item xs={12} md={6} key={r.id}>
              <Card sx={{ p: 2.5, height: '100%', display: 'flex', flexDirection: 'column' }}>
                <Stack direction="row" spacing={1.5} alignItems="flex-start" sx={{ mb: 1.5 }}>
                  <Box
                    sx={{
                      width: 42,
                      height: 42,
                      borderRadius: 2,
                      bgcolor: '#EEF2FF',
                      color: 'primary.main',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <FileText size={20} />
                  </Box>
                  <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                    <Typography variant="subtitle1" fontWeight={700} noWrap>{r.filename}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      {r.file_type} · {formatSize(r.file_size)} · Uploaded {new Date(r.created_at).toLocaleDateString()}
                    </Typography>
                  </Box>
                  <Chip label={`${r.extracted_skills?.length || 0} skills`} size="small" color="primary" variant="outlined" />
                </Stack>

                <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap sx={{ mb: 2, flexGrow: 1 }}>
                  {(r.extracted_skills || []).slice(0, 8).map((s) => (
                    <Chip key={s.name} label={s.name} size="small" sx={{ bgcolor: '#F1F5F9' }} />
                  ))}
                  {(r.extracted_skills?.length || 0) > 8 && (
                    <Chip label={`+${r.extracted_skills.length - 8} more`} size="small" variant="outlined" />
                  )}
                  {(r.extracted_skills?.length || 0) === 0 && (
                    <Typography variant="caption" color="text.secondary">No catalog skills detected.</Typography>
                  )}
                </Stack>

                <Divider sx={{ mb: 1.5 }} />
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Stack direction="row" spacing={0.5}>
                    <Tooltip title="Preview extracted details">
                      <IconButton size="small" onClick={() => handlePreview(r.id)}><Eye size={18} /></IconButton>
                    </Tooltip>
                    <Tooltip title="Reprocess resume">
                      <IconButton
                        size="small"
                        disabled={reprocessingId === r.id}
                        onClick={() => handleReprocess(r.id)}
                      >
                        {reprocessingId === r.id ? <CircularProgress size={16} /> : <RefreshCw size={18} />}
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Download original file">
                      <IconButton size="small" onClick={() => resumeService.download(r.id, r.filename).catch((err) => showToast(extractErrorMessage(err), 'error'))}>
                        <Download size={18} />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Delete resume">
                      <IconButton size="small" color="error" onClick={() => handleDelete(r.id, r.filename)}>
                        <Trash2 size={18} />
                      </IconButton>
                    </Tooltip>
                  </Stack>
                  <Stack direction="row" spacing={1}>
                    <Button
                      size="small"
                      variant="outlined"
                      startIcon={<BrainCircuit size={15} />}
                      onClick={() => navigate(`/insights?resumeId=${r.id}`)}
                    >
                      AI Insights
                    </Button>
                    <Button
                      size="small"
                      variant="contained"
                      startIcon={<ScanSearch size={15} />}
                      onClick={() => navigate(`/analysis?resumeId=${r.id}`)}
                    >
                      Analyze
                    </Button>
                  </Stack>
                </Stack>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}

      {/* Persisted AI Analysis History */}
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mt: 4, mb: 2 }} flexWrap="wrap" useFlexGap>
        <Typography variant="h6" fontWeight={700}>
          Saved AI Analysis Reports ({aiHistory.length})
        </Typography>
        {aiHistory.length >= 2 && (
          <Button
            size="small"
            variant="contained"
            disabled={compareIds.length !== 2 || comparing}
            onClick={handleOpenCompare}
          >
            {comparing ? 'Loading...' : `Compare Selected (${compareIds.length}/2)`}
          </Button>
        )}
      </Stack>
      {aiHistory.length === 0 ? (
        <Card sx={{ p: 3, textAlign: 'center' }}>
          <Typography variant="body2" color="text.secondary">
            No saved AI resume analysis reports yet. Click &ldquo;AI Insights&rdquo; on any resume above to run and save an analysis.
          </Typography>
        </Card>
      ) : (
        <Stack spacing={1.25} sx={{ mb: 3 }}>
          {aiHistory.map((a) => (
            <Card key={a.id} sx={{ p: 2, cursor: 'pointer', '&:hover': { borderColor: 'primary.light' } }} onClick={() => navigate(`/insights?analysisId=${a.id}`)}>
              <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} spacing={1}>
                <Stack direction="row" spacing={1} alignItems="center">
                  {aiHistory.length >= 2 && (
                    <Checkbox
                      size="small"
                      checked={compareIds.includes(a.id)}
                      onClick={(e) => toggleCompareId(e, a.id)}
                      inputProps={{ 'aria-label': `Select analysis ${a.id} to compare` }}
                    />
                  )}
                  <Box>
                    <Typography variant="subtitle2" fontWeight={700}>{a.resume_filename}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      {a.esco_skills_count} ESCO skills · {a.occupations_count} occupations · {a.skill_gaps_count} gaps · {new Date(a.created_at).toLocaleString()}
                    </Typography>
                  </Box>
                </Stack>
                <Stack direction="row" spacing={1} alignItems="center">
                  <Chip label={`${a.predicted_category || 'N/A'} (${a.confidence_pct ?? 0}%)`} size="small" color="primary" />
                  <Button
                    size="small"
                    color="error"
                    onClick={async (e) => {
                      e.stopPropagation();
                      try {
                        await intelligenceService.deleteAnalysis(a.id);
                        setAiHistory((prev) => prev.filter((x) => x.id !== a.id));
                        showToast('Analysis report deleted.', 'info');
                      } catch (err) {
                        showToast(extractErrorMessage(err), 'error');
                      }
                    }}
                  >
                    Delete
                  </Button>
                </Stack>
              </Stack>
            </Card>
          ))}
        </Stack>
      )}

      {/* Compare Analyses Dialog */}
      <Dialog open={compareOpen} onClose={() => setCompareOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>Side-by-Side AI Analysis Comparison</DialogTitle>
        <DialogContent dividers>
          {compareData && (
            <Stack spacing={2.5}>
              <Grid container spacing={2}>
                {[compareData.a, compareData.b].map((rep, i) => (
                  <Grid item xs={12} sm={6} key={i}>
                    <Card variant="outlined" sx={{ p: 2 }}>
                      <Typography variant="caption" color="text.secondary" fontWeight={700}>
                        REPORT #{rep.analysis_id} · {rep.resume?.filename}
                      </Typography>
                      <Typography variant="h6" fontWeight={800} color="primary.main" sx={{ mt: 0.5 }}>
                        {rep.classification?.category_display || 'N/A'}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Confidence: {rep.classification?.confidence_pct ?? 0}% · ESCO Skills: {rep.esco_skills?.length || 0}
                      </Typography>
                      <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.75 }}>
                        Top ESCO role: {rep.occupation_recommendations?.[0]?.label || 'N/A'}
                      </Typography>
                    </Card>
                  </Grid>
                ))}
              </Grid>
              <Box>
                <Typography variant="subtitle2" fontWeight={700} color="success.dark" sx={{ mb: 0.75 }}>
                  Shared ESCO Skills ({compareData.shared.length})
                </Typography>
                <Stack direction="row" spacing={0.6} flexWrap="wrap" useFlexGap>
                  {compareData.shared.length === 0 ? <Typography variant="caption" color="text.secondary">None</Typography> : compareData.shared.map((s) => <Chip key={s} label={s} size="small" color="success" variant="outlined" />)}
                </Stack>
              </Box>
              <Grid container spacing={2}>
                <Grid item xs={12} sm={6}>
                  <Typography variant="subtitle2" fontWeight={700} color="primary.main" sx={{ mb: 0.75 }}>
                    Only in Report #{compareData.a.analysis_id} ({compareData.onlyA.length})
                  </Typography>
                  <Stack direction="row" spacing={0.6} flexWrap="wrap" useFlexGap>
                    {compareData.onlyA.length === 0 ? <Typography variant="caption" color="text.secondary">None</Typography> : compareData.onlyA.map((s) => <Chip key={s} label={s} size="small" />)}
                  </Stack>
                </Grid>
                <Grid item xs={12} sm={6}>
                  <Typography variant="subtitle2" fontWeight={700} color="secondary.main" sx={{ mb: 0.75 }}>
                    Only in Report #{compareData.b.analysis_id} ({compareData.onlyB.length})
                  </Typography>
                  <Stack direction="row" spacing={0.6} flexWrap="wrap" useFlexGap>
                    {compareData.onlyB.length === 0 ? <Typography variant="caption" color="text.secondary">None</Typography> : compareData.onlyB.map((s) => <Chip key={s} label={s} size="small" />)}
                  </Stack>
                </Grid>
              </Grid>
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCompareOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>

      {/* Preview Dialog */}
      <Dialog open={previewOpen} onClose={() => setPreviewOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>{selectedResume?.filename}</DialogTitle>
        <DialogContent dividers>
          {selectedResume && (
            <Stack spacing={2.5}>
              <Box>
                <Typography variant="subtitle2" fontWeight={700} color="primary" sx={{ mb: 0.75 }}>
                  Detected Contact Info
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Name: {selectedResume.personal_information?.name || 'Not detected'} ·{' '}
                  Email: {selectedResume.personal_information?.email || 'Not detected'} ·{' '}
                  Phone: {selectedResume.personal_information?.phone || 'Not detected'}
                </Typography>
              </Box>
              <Box>
                <Typography variant="subtitle2" fontWeight={700} color="primary" sx={{ mb: 1 }}>
                  Extracted Skills ({selectedResume.extracted_skills?.length || 0})
                </Typography>
                <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                  {(selectedResume.extracted_skills || []).map((s) => (
                    <Chip key={s.name} label={`${s.name} (${s.category})`} size="small" />
                  ))}
                </Stack>
              </Box>
              {(selectedResume.extracted_education?.length || 0) > 0 && (
                <Box>
                  <Typography variant="subtitle2" fontWeight={700} color="primary" sx={{ mb: 0.75 }}>
                    Education Entries
                  </Typography>
                  {selectedResume.extracted_education.map((e, i) => (
                    <Typography key={i} variant="body2">• {e.raw}</Typography>
                  ))}
                </Box>
              )}
              {(selectedResume.extracted_experience?.length || 0) > 0 && (
                <Box>
                  <Typography variant="subtitle2" fontWeight={700} color="primary" sx={{ mb: 0.75 }}>
                    Experience Entries
                  </Typography>
                  {selectedResume.extracted_experience.map((e, i) => (
                    <Box key={i} sx={{ mb: 1 }}>
                      <Typography variant="body2" fontWeight={600}>
                        {e.title_line} {e.is_internship && <Chip label="Internship" size="small" sx={{ ml: 0.5 }} />}
                      </Typography>
                    </Box>
                  ))}
                </Box>
              )}
              <Box>
                <Typography variant="subtitle2" fontWeight={700} color="primary" sx={{ mb: 0.75 }}>
                  Extracted Raw Text Preview
                </Typography>
                <Box
                  sx={{
                    p: 2,
                    bgcolor: '#F8FAFC',
                    borderRadius: 2,
                    border: '1px solid #E2E8F0',
                    maxHeight: 240,
                    overflow: 'auto',
                    fontFamily: 'monospace',
                    fontSize: 12,
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {selectedResume.raw_text}
                </Box>
              </Box>
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPreviewOpen(false)}>Close</Button>
          {selectedResume && (
            <Button variant="contained" onClick={() => navigate(`/analysis?resumeId=${selectedResume.id}`)}>
              Use for Analysis
            </Button>
          )}
        </DialogActions>
      </Dialog>
    </Box>
  );
}
