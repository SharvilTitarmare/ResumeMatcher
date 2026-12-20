import React from 'react';
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  AppBar,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Container,
  Grid,
  LinearProgress,
  Stack,
  Toolbar,
  Typography,
} from '@mui/material';
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Cpu,
  FileSearch,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  Target,
  UploadCloud,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: FileSearch,
    title: 'Multi-Format Resume Parsing',
    desc: 'Extract structured contact info, education, experience, projects, certifications, and categorized skills from PDF, DOCX, and TXT resumes.',
  },
  {
    icon: Cpu,
    title: 'Weighted Hybrid Matching',
    desc: 'Combines TF-IDF cosine similarity, keyword overlap, Sentence-Transformer semantic similarity, skill matching, and experience comparison.',
  },
  {
    icon: Target,
    title: 'Skill-Gap Analysis',
    desc: 'Instantly separates matched, missing, and bonus skills with mention counts, category grouping, and relevance indicators.',
  },
  {
    icon: ShieldCheck,
    title: 'Heuristic ATS Feedback',
    desc: 'Checks resume sections, contact details, missing keywords, quantifiable achievements, strong action verbs, and length thresholds.',
  },
  {
    icon: BookOpen,
    title: 'Learning Recommendations',
    desc: 'Curates official documentation and provider search links organized into a multi-phase learning roadmap with progress tracking.',
  },
  {
    icon: MessageSquare,
    title: 'Contextual Career Advisor',
    desc: 'Interactive advisor grounded in your actual skills and latest analysis, with optional Gemini/OpenAI integration and rule-based fallback.',
  },
];

const STEPS = [
  { num: '01', title: 'Upload Resume', desc: 'Securely upload PDF, DOCX, or TXT files and inspect extracted skills and sections.' },
  { num: '02', title: 'Add Job Description', desc: 'Paste your target role details, optional experience/education requirements, and company.' },
  { num: '03', title: 'Get Match Insights', desc: 'Review weighted compatibility scores, missing skills, keyword gaps, and ATS heuristics.' },
  { num: '04', title: 'Close Skill Gaps', desc: 'Follow learning roadmaps, track progress, consult the advisor, and download PDF reports.' },
];

const FAQS = [
  {
    q: 'Is the SkillMatch compatibility score an official ATS vendor score?',
    a: 'No. Compatibility and ATS scores are transparent, application-defined analytical estimates built from TF-IDF, keyword overlap, semantic similarity (when a model is loaded), skill matching, and experience heuristics. They do not guarantee hiring outcomes.',
  },
  {
    q: 'Does semantic matching require an internet connection?',
    a: 'SkillMatch loads a real SentenceTransformer model (all-MiniLM-L6-v2 or a locally cached compatible model). If no model is available in an offline environment, SkillMatch explicitly marks semantic similarity as unavailable rather than inventing a score.',
  },
  {
    q: 'How does the Career Advisor work without an LLM API key?',
    a: 'You can optionally configure GEMINI_API_KEY or OPENAI_API_KEY on the backend for generative answers. Without a key, the advisor runs in a clearly labeled rule-based contextual mode grounded in your real analysis data.',
  },
  {
    q: 'Are course prices or ratings fabricated?',
    a: 'No. SkillMatch links directly to official documentation and live provider search pages (FreeCodeCamp, Coursera, Udemy, YouTube, cloud training portals) and leaves price, duration, and rating blank unless verified by an API.',
  },
];

export default function LandingPage() {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  const handlePrimaryCta = () => navigate(isAuthenticated ? '/analysis' : '/register');

  return (
    <Box sx={{ bgcolor: '#FFFFFF', minHeight: '100vh' }}>
      {/* Navigation */}
      <AppBar
        position="sticky"
        elevation={0}
        sx={{
          bgcolor: 'rgba(255,255,255,0.9)',
          backdropFilter: 'blur(10px)',
          borderBottom: '1px solid #E2E8F0',
          color: 'text.primary',
        }}
      >
        <Container maxWidth="lg">
          <Toolbar disableGutters sx={{ justifyContent: 'space-between', py: 0.75 }}>
            <Stack direction="row" spacing={1.25} alignItems="center" sx={{ cursor: 'pointer' }} onClick={() => navigate('/')}>
              <Box
                sx={{
                  width: 36,
                  height: 36,
                  borderRadius: 2.5,
                  background: 'linear-gradient(135deg, #4338CA 0%, #7C3AED 100%)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#fff',
                }}
              >
                <Sparkles size={20} />
              </Box>
              <Typography variant="h6" fontWeight={800}>
                Skill<span style={{ color: '#6D28D9' }}>Match</span>
              </Typography>
            </Stack>

            <Stack direction="row" spacing={3} sx={{ display: { xs: 'none', md: 'flex' } }}>
              <a href="#how-it-works"><Typography variant="body2" fontWeight={500} color="text.secondary">How It Works</Typography></a>
              <a href="#features"><Typography variant="body2" fontWeight={500} color="text.secondary">Features</Typography></a>
              <a href="#scoring"><Typography variant="body2" fontWeight={500} color="text.secondary">AI Matching</Typography></a>
              <a href="#faq"><Typography variant="body2" fontWeight={500} color="text.secondary">FAQ</Typography></a>
            </Stack>

            <Stack direction="row" spacing={1.25}>
              {isAuthenticated ? (
                <Button variant="contained" onClick={() => navigate('/dashboard')} endIcon={<ArrowRight size={16} />}>
                  Go to Dashboard
                </Button>
              ) : (
                <>
                  <Button variant="text" onClick={() => navigate('/login')}>Sign In</Button>
                  <Button variant="contained" onClick={() => navigate('/register')}>Get Started</Button>
                </>
              )}
            </Stack>
          </Toolbar>
        </Container>
      </AppBar>

      {/* Hero Section */}
      <Box className="sm-hero-bg" sx={{ pt: { xs: 7, md: 10 }, pb: { xs: 8, md: 12 } }}>
        <Container maxWidth="lg">
          <Grid container spacing={5} alignItems="center">
            <Grid item xs={12} md={6}>
              <Chip
                icon={<Sparkles size={14} />}
                label="AI-Assisted Resume & Career Platform"
                sx={{
                  mb: 2.5,
                  bgcolor: '#EEF2FF',
                  color: '#4338CA',
                  fontWeight: 600,
                  px: 0.75,
                }}
              />
              <Typography variant="h2" sx={{ fontSize: { xs: '2.3rem', md: '3.2rem' }, lineHeight: 1.12, mb: 2.5 }}>
                Your Resume. Your Skills.{' '}
                <span className="sm-gradient-text">Your Next Opportunity.</span>
              </Typography>
              <Typography variant="body1" color="text.secondary" sx={{ fontSize: 17, lineHeight: 1.7, mb: 4, maxWidth: 540 }}>
                Upload your resume, benchmark it against real job descriptions, uncover missing technical skills,
                review transparent ATS feedback, and follow a structured learning roadmap — all in one unified platform.
              </Typography>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                <Button
                  variant="contained"
                  size="large"
                  onClick={handlePrimaryCta}
                  endIcon={<ArrowRight size={18} />}
                  sx={{ px: 3.5, py: 1.5, fontSize: 15 }}
                >
                  Analyze My Resume
                </Button>
                <Button
                  variant="outlined"
                  size="large"
                  href="#features"
                  sx={{ px: 3.5, py: 1.5, fontSize: 15 }}
                >
                  Explore Features
                </Button>
              </Stack>
              <Stack direction="row" spacing={3} sx={{ mt: 4 }} flexWrap="wrap" useFlexGap>
                {['PDF / DOCX / TXT Parsing', 'Transparent Scoring Formula', 'PDF Report Export'].map((item) => (
                  <Stack key={item} direction="row" spacing={0.75} alignItems="center">
                    <CheckCircle2 size={16} color="#059669" />
                    <Typography variant="caption" color="text.secondary" fontWeight={600}>
                      {item}
                    </Typography>
                  </Stack>
                ))}
              </Stack>
            </Grid>

            {/* Product Preview Card */}
            <Grid item xs={12} md={6}>
              <Card sx={{ p: 3, borderRadius: 4, boxShadow: '0 20px 60px rgba(67, 56, 202, 0.12)' }}>
                <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2.5 }}>
                  <Box>
                    <Typography variant="caption" color="text.secondary" fontWeight={600}>
                      ILLUSTRATIVE ANALYSIS PREVIEW
                    </Typography>
                    <Typography variant="h6" fontWeight={700}>Full-Stack Python Developer</Typography>
                  </Box>
                  <Chip label="Moderate Match" color="primary" size="small" />
                </Stack>
                <Stack spacing={1.75} sx={{ mb: 2.5 }}>
                  {[
                    { label: 'TF-IDF Similarity (25%)', val: 72 },
                    { label: 'Keyword Overlap (20%)', val: 68 },
                    { label: 'Semantic Similarity (20%)', val: 79 },
                    { label: 'Skill Matching (25%)', val: 75 },
                    { label: 'Experience Match (10%)', val: 85 },
                  ].map((m) => (
                    <Box key={m.label}>
                      <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.5 }}>
                        <Typography variant="caption" fontWeight={600} color="text.secondary">{m.label}</Typography>
                        <Typography variant="caption" fontWeight={700}>{m.val}%</Typography>
                      </Stack>
                      <LinearProgress
                        variant="determinate"
                        value={m.val}
                        sx={{ height: 7, borderRadius: 4, bgcolor: '#E2E8F0' }}
                      />
                    </Box>
                  ))}
                </Stack>
                <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                  <Chip label="Python" size="small" sx={{ bgcolor: '#D1FAE5', color: '#065F46' }} />
                  <Chip label="FastAPI" size="small" sx={{ bgcolor: '#D1FAE5', color: '#065F46' }} />
                  <Chip label="React" size="small" sx={{ bgcolor: '#D1FAE5', color: '#065F46' }} />
                  <Chip label="Missing: Docker" size="small" sx={{ bgcolor: '#FEE2E2', color: '#991B1B' }} />
                  <Chip label="Missing: PostgreSQL" size="small" sx={{ bgcolor: '#FEE2E2', color: '#991B1B' }} />
                </Stack>
              </Card>
            </Grid>
          </Grid>
        </Container>
      </Box>

      {/* How It Works */}
      <Container id="how-it-works" maxWidth="lg" sx={{ py: 9 }}>
        <Box sx={{ textAlign: 'center', mb: 6 }}>
          <Typography variant="overline" color="primary" fontWeight={700}>HOW IT WORKS</Typography>
          <Typography variant="h3" sx={{ mt: 0.5, mb: 1.5 }}>Four Steps from Resume to Readiness</Typography>
          <Typography color="text.secondary" maxWidth={600} mx="auto">
            A connected workflow that turns raw job descriptions into measurable skill gaps and practical next steps.
          </Typography>
        </Box>
        <Grid container spacing={3}>
          {STEPS.map((s) => (
            <Grid item xs={12} sm={6} md={3} key={s.num}>
              <Card sx={{ height: '100%', p: 2.5 }}>
                <Typography variant="h4" fontWeight={800} sx={{ color: 'rgba(67,56,202,0.22)', mb: 1.5 }}>
                  {s.num}
                </Typography>
                <Typography variant="h6" fontWeight={700} sx={{ mb: 1 }}>{s.title}</Typography>
                <Typography variant="body2" color="text.secondary">{s.desc}</Typography>
              </Card>
            </Grid>
          ))}
        </Grid>
      </Container>

      {/* Features */}
      <Box id="features" sx={{ bgcolor: '#F8FAFC', py: 9 }}>
        <Container maxWidth="lg">
          <Box sx={{ textAlign: 'center', mb: 6 }}>
            <Typography variant="overline" color="primary" fontWeight={700}>PLATFORM FEATURES</Typography>
            <Typography variant="h3" sx={{ mt: 0.5, mb: 1.5 }}>Everything You Need in One Platform</Typography>
          </Box>
          <Grid container spacing={3}>
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <Grid item xs={12} sm={6} md={4} key={title}>
                <Card sx={{ height: '100%', p: 2.5 }}>
                  <Box
                    sx={{
                      width: 44,
                      height: 44,
                      borderRadius: 2.5,
                      bgcolor: '#EEF2FF',
                      color: '#4338CA',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      mb: 2,
                    }}
                  >
                    <Icon size={22} />
                  </Box>
                  <Typography variant="h6" fontWeight={700} sx={{ mb: 1 }}>{title}</Typography>
                  <Typography variant="body2" color="text.secondary" lineHeight={1.6}>{desc}</Typography>
                </Card>
              </Grid>
            ))}
          </Grid>
        </Container>
      </Box>

      {/* AI Matching Formula */}
      <Container id="scoring" maxWidth="lg" sx={{ py: 9 }}>
        <Grid container spacing={5} alignItems="center">
          <Grid item xs={12} md={6}>
            <Typography variant="overline" color="primary" fontWeight={700}>TRANSPARENT AI/ML ENGINE</Typography>
            <Typography variant="h3" sx={{ mt: 0.5, mb: 2 }}>Multi-Factor Weighted Compatibility Scoring</Typography>
            <Typography color="text.secondary" lineHeight={1.7} sx={{ mb: 3 }}>
              Instead of a black-box number, SkillMatch breaks down how your resume compares across five normalized
              signals. Whenever a component is unavailable (for example, no experience requirement in the job description),
              it is clearly labeled and the remaining weights are proportionally renormalized.
            </Typography>
            <Card sx={{ p: 2.5, bgcolor: '#EEF2FF', border: '1px solid #C7D2FE' }}>
              <Typography variant="subtitle2" fontWeight={700} color="primary.dark" sx={{ mb: 0.75 }}>
                Weighted Compatibility Formula
              </Typography>
              <Typography sx={{ fontFamily: 'monospace', fontSize: 15, fontWeight: 700, color: '#312E81' }}>
                S = 0.25·T + 0.20·K + 0.20·M + 0.25·R + 0.10·E
              </Typography>
              <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
                T = TF-IDF Similarity · K = Keyword Overlap · M = Semantic Similarity · R = Skill Match · E = Experience Match
              </Typography>
            </Card>
          </Grid>
          <Grid item xs={12} md={6}>
            <Grid container spacing={2}>
              {[
                { icon: BarChart3, title: 'Skill-Gap Analysis', desc: 'Matched, missing, and additional skills categorized across 9 domains.' },
                { icon: BookOpen, title: 'Learning Roadmaps', desc: 'Phased study paths linked to official docs and major learning platforms.' },
                { icon: MessageSquare, title: 'Career Advisor', desc: 'Ask why a score is low or build a 30-day learning roadmap from real results.' },
                { icon: UploadCloud, title: 'PDF Reports', desc: 'Export clean analysis reports to track improvement across resume iterations.' },
              ].map(({ icon: Icon, title, desc }) => (
                <Grid item xs={12} sm={6} key={title}>
                  <Card sx={{ p: 2.25, height: '100%' }}>
                    <Icon size={20} color="#6D28D9" />
                    <Typography variant="subtitle1" fontWeight={700} sx={{ mt: 1.25, mb: 0.5 }}>{title}</Typography>
                    <Typography variant="body2" color="text.secondary">{desc}</Typography>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </Grid>
        </Grid>
      </Container>

      {/* Benefits Strip */}
      <Box sx={{ background: 'linear-gradient(135deg, #312E81 0%, #5B21B6 100%)', color: '#fff', py: 7 }}>
        <Container maxWidth="lg">
          <Grid container spacing={4} alignItems="center">
            <Grid item xs={12} md={8}>
              <Typography variant="h4" fontWeight={700} sx={{ mb: 1 }}>
                Ready to see how your resume aligns with your next role?
              </Typography>
              <Typography sx={{ color: 'rgba(255,255,255,0.82)' }}>
                Create an account to upload resumes, run unlimited analyses, track learning progress, and export reports.
              </Typography>
            </Grid>
            <Grid item xs={12} md={4} sx={{ textAlign: { md: 'right' } }}>
              <Button
                variant="contained"
                size="large"
                onClick={handlePrimaryCta}
                sx={{ bgcolor: '#FFFFFF', color: '#312E81', background: '#FFFFFF', '&:hover': { bgcolor: '#EEF2FF' } }}
              >
                Start Free Analysis
              </Button>
            </Grid>
          </Grid>
        </Container>
      </Box>

      {/* FAQ */}
      <Container id="faq" maxWidth="md" sx={{ py: 9 }}>
        <Typography variant="h3" textAlign="center" sx={{ mb: 5 }}>Frequently Asked Questions</Typography>
        <Stack spacing={1.5}>
          {FAQS.map((item) => (
            <Accordion key={item.q} elevation={0} sx={{ border: '1px solid #E2E8F0', borderRadius: '12px !important', '&:before': { display: 'none' } }}>
              <AccordionSummary expandIcon={<ChevronDown size={18} />}>
                <Typography fontWeight={600}>{item.q}</Typography>
              </AccordionSummary>
              <AccordionDetails>
                <Typography variant="body2" color="text.secondary" lineHeight={1.65}>{item.a}</Typography>
              </AccordionDetails>
            </Accordion>
          ))}
        </Stack>
      </Container>

      {/* Footer */}
      <Box sx={{ borderTop: '1px solid #E2E8F0', py: 4, bgcolor: '#F8FAFC' }}>
        <Container maxWidth="lg">
          <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems="center" spacing={2}>
            <Typography variant="body2" fontWeight={700}>
              Skill<span style={{ color: '#6D28D9' }}>Match</span> — AI-Powered Resume Analysis & Career Development Platform
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Built with FastAPI, React, Material UI, SQLAlchemy, Scikit-learn & Sentence Transformers
            </Typography>
          </Stack>
        </Container>
      </Box>
    </Box>
  );
}
