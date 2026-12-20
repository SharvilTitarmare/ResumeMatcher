import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  CircularProgress,
  Divider,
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
import { RotateCcw, ScanSearch, Trash2, UploadCloud } from 'lucide-react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { analysisService } from '../services/analysisService';
import { extractErrorMessage } from '../services/api';
import { resumeService } from '../services/resumeService';
import { getScoreColor } from '../components/common/ScoreCircle';

export default function AnalysisPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { showToast } = useToast();

  const [resumes, setResumes] = useState([]);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const [resumeId, setResumeId] = useState(params.get('resumeId') || '');
  const [jobTitle, setJobTitle] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [description, setDescription] = useState('');
  const [requiredExperience, setRequiredExperience] = useState('');
  const [requiredEducation, setRequiredEducation] = useState('');
  const [additionalRequirements, setAdditionalRequirements] = useState('');

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [rList, aList] = await Promise.all([resumeService.list(), analysisService.list()]);
        setResumes(rList);
        setHistory(aList);
        if (!params.get('resumeId') && rList.length > 0) {
          setResumeId(String(rList[0].id));
        }
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [params]);

  const handleClear = () => {
    setJobTitle('');
    setCompanyName('');
    setDescription('');
    setRequiredExperience('');
    setRequiredEducation('');
    setAdditionalRequirements('');
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!resumeId) {
      setError('Please select or upload a resume first.');
      return;
    }
    if (jobTitle.trim().length < 2) {
      setError('Please enter a valid job title.');
      return;
    }
    if (description.trim().length < 30) {
      setError('Please paste a job description of at least 30 characters.');
      return;
    }
    setAnalyzing(true);
    try {
      const result = await analysisService.analyze({
        resume_id: Number(resumeId),
        job_title: jobTitle.trim(),
        company_name: companyName.trim(),
        description: description.trim(),
        required_experience: requiredExperience.trim(),
        required_education: requiredEducation.trim(),
        additional_requirements: additionalRequirements.trim(),
      });
      showToast('Analysis completed successfully!', 'success');
      navigate(`/analysis/${result.id}`);
    } catch (err) {
      setError(extractErrorMessage(err, 'Analysis failed.'));
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDeleteHistory = async (e, id) => {
    e.stopPropagation();
    try {
      await analysisService.remove(id);
      setHistory((prev) => prev.filter((a) => a.id !== id));
      showToast('Analysis deleted.', 'info');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    }
  };

  if (loading) {
    return <Box sx={{ py: 10, textAlign: 'center' }}><CircularProgress /></Box>;
  }

  return (
    <Box>
      <Typography variant="h4" fontWeight={800} sx={{ mb: 0.5 }}>Job Compatibility Analysis</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Compare an uploaded resume against a target job description using TF-IDF, keyword overlap,
        semantic similarity, skill matching, and experience comparison.
      </Typography>

      {resumes.length === 0 ? (
        <Card sx={{ p: 4, textAlign: 'center', mb: 3 }}>
          <Typography variant="h6" fontWeight={700} sx={{ mb: 1 }}>No Resumes Found</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
            Upload a PDF, DOCX, or TXT resume before running a job compatibility analysis.
          </Typography>
          <Button variant="contained" startIcon={<UploadCloud size={18} />} onClick={() => navigate('/resumes')}>
            Go to Resume Upload
          </Button>
        </Card>
      ) : (
        <Card sx={{ p: { xs: 2.5, md: 3.5 }, mb: 4 }}>
          {error && <Alert severity="error" sx={{ mb: 2.5 }}>{error}</Alert>}
          <Box component="form" onSubmit={handleSubmit}>
            <Grid container spacing={2.5}>
              <Grid item xs={12} md={6}>
                <FormControl fullWidth required>
                  <InputLabel id="resume-select-label">Select Resume</InputLabel>
                  <Select
                    labelId="resume-select-label"
                    label="Select Resume"
                    value={resumeId}
                    onChange={(e) => setResumeId(e.target.value)}
                  >
                    {resumes.map((r) => (
                      <MenuItem key={r.id} value={String(r.id)}>
                        {r.filename} ({r.extracted_skills?.length || 0} skills)
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Grid>
              <Grid item xs={12} md={6}>
                <TextField
                  label="Job Title"
                  fullWidth
                  required
                  placeholder="e.g., Full-Stack Python Developer"
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                />
              </Grid>
              <Grid item xs={12} md={4}>
                <TextField
                  label="Company Name"
                  fullWidth
                  placeholder="e.g., Acme Corp"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                />
              </Grid>
              <Grid item xs={12} md={4}>
                <TextField
                  label="Required Experience (Optional)"
                  fullWidth
                  placeholder="e.g., 2 years or Entry-level"
                  value={requiredExperience}
                  onChange={(e) => setRequiredExperience(e.target.value)}
                />
              </Grid>
              <Grid item xs={12} md={4}>
                <TextField
                  label="Required Education (Optional)"
                  fullWidth
                  placeholder="e.g., Bachelor's in Computer Science"
                  value={requiredEducation}
                  onChange={(e) => setRequiredEducation(e.target.value)}
                />
              </Grid>
              <Grid item xs={12}>
                <TextField
                  label="Job Description"
                  fullWidth
                  required
                  multiline
                  minRows={7}
                  placeholder="Paste the full job description including responsibilities and required technical skills..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </Grid>
              <Grid item xs={12}>
                <TextField
                  label="Additional Job Requirements (Optional)"
                  fullWidth
                  multiline
                  minRows={2}
                  placeholder="Any preferred certifications, domain tools, or bonus requirements..."
                  value={additionalRequirements}
                  onChange={(e) => setAdditionalRequirements(e.target.value)}
                />
              </Grid>

              {analyzing && (
                <Grid item xs={12}>
                  <LinearProgress sx={{ borderRadius: 4, height: 8, mb: 1 }} />
                  <Typography variant="caption" color="primary" fontWeight={600}>
                    Running NLP preprocessing, TF-IDF, keyword extraction, semantic embeddings, skill matching, and ATS heuristics...
                  </Typography>
                </Grid>
              )}

              <Grid item xs={12}>
                <Stack direction="row" spacing={1.5} justifyContent="flex-end">
                  <Button variant="outlined" startIcon={<RotateCcw size={16} />} onClick={handleClear} disabled={analyzing}>
                    Clear Form
                  </Button>
                  <Button type="submit" variant="contained" size="large" startIcon={<ScanSearch size={18} />} disabled={analyzing}>
                    {analyzing ? 'Analyzing...' : 'Analyze Resume'}
                  </Button>
                </Stack>
              </Grid>
            </Grid>
          </Box>
        </Card>
      )}

      {/* Analysis History */}
      <Typography variant="h6" fontWeight={700} sx={{ mb: 2 }}>
        Analysis History ({history.length})
      </Typography>
      {history.length === 0 ? (
        <Card sx={{ p: 3, textAlign: 'center' }}>
          <Typography variant="body2" color="text.secondary">No saved analyses yet.</Typography>
        </Card>
      ) : (
        <Stack spacing={1.5}>
          {history.map((a) => (
            <Card
              key={a.id}
              onClick={() => navigate(`/analysis/${a.id}`)}
              sx={{
                p: 2.25,
                cursor: 'pointer',
                '&:hover': { borderColor: 'primary.light', bgcolor: '#FAFBFD' },
              }}
            >
              <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ xs: 'flex-start', sm: 'center' }} spacing={1.5}>
                <Box>
                  <Typography variant="subtitle1" fontWeight={700}>{a.job_title}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    {a.company_name || 'Company unspecified'} · Resume: {a.resume_filename} ·{' '}
                    {a.matched_count} matched / {a.missing_count} missing · {new Date(a.created_at).toLocaleString()}
                  </Typography>
                </Box>
                <Stack direction="row" spacing={1} alignItems="center">
                  <Chip
                    label={`Match: ${a.overall_score.toFixed(1)}%`}
                    size="small"
                    sx={{ bgcolor: getScoreColor(a.overall_score), color: '#fff', fontWeight: 700 }}
                  />
                  <Chip label={`ATS: ${a.ats_score.toFixed(0)}`} size="small" variant="outlined" />
                  <Button
                    size="small"
                    color="error"
                    onClick={(e) => handleDeleteHistory(e, a.id)}
                    startIcon={<Trash2 size={14} />}
                  >
                    Delete
                  </Button>
                </Stack>
              </Stack>
            </Card>
          ))}
        </Stack>
      )}
    </Box>
  );
}
