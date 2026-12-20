import React, { useState } from 'react';
import {
  AppBar,
  Avatar,
  Box,
  Divider,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Tooltip,
  Typography,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import {
  BookOpen,
  BrainCircuit,
  Compass,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  ScanSearch,
  Settings,
  Sparkles,
  User,
} from 'lucide-react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

const DRAWER_WIDTH = 252;

const NAV_ITEMS = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Resumes', path: '/resumes', icon: FileText },
  { label: 'AI Insights', path: '/insights', icon: BrainCircuit },
  { label: 'ESCO Explorer', path: '/esco', icon: Compass },
  { label: 'Job Analysis', path: '/analysis', icon: ScanSearch },
  { label: 'Recommendations', path: '/recommendations', icon: BookOpen },
  { label: 'Career Advisor', path: '/advisor', icon: MessageSquare },
  { label: 'Profile', path: '/profile', icon: User },
  { label: 'Settings', path: '/settings', icon: Settings },
];

export default function AppLayout({ children }) {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();

  const handleNav = (path) => {
    navigate(path);
    if (isMobile) setMobileOpen(false);
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const initials = user
    ? `${user.first_name?.[0] || ''}${user.last_name?.[0] || ''}`.toUpperCase() || user.username?.[0]?.toUpperCase() || 'U'
    : 'U';

  const drawerContent = (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', bgcolor: '#FFFFFF' }}>
      <Box
        onClick={() => handleNav('/dashboard')}
        sx={{
          px: 2.5,
          py: 2.25,
          display: 'flex',
          alignItems: 'center',
          gap: 1.25,
          cursor: 'pointer',
        }}
      >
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
        <Box>
          <Typography variant="h6" sx={{ fontSize: 18, lineHeight: 1.1, fontWeight: 800 }}>
            Skill<span style={{ color: '#6D28D9' }}>Match</span>
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Career Intelligence
          </Typography>
        </Box>
      </Box>

      <Divider sx={{ mx: 2, mb: 1.5 }} />

      <List sx={{ px: 1.5, flexGrow: 1 }}>
        {NAV_ITEMS.map(({ label, path, icon: Icon }) => {
          const active =
            location.pathname === path ||
            (path === '/analysis' && location.pathname.startsWith('/analysis/'));
          return (
            <ListItemButton
              key={path}
              onClick={() => handleNav(path)}
              selected={active}
              sx={{
                borderRadius: 2.5,
                mb: 0.5,
                py: 1.1,
                px: 1.5,
                color: active ? 'primary.main' : 'text.secondary',
                bgcolor: active ? 'rgba(67, 56, 202, 0.08) !important' : 'transparent',
                '&:hover': { bgcolor: 'rgba(67, 56, 202, 0.05)' },
              }}
            >
              <ListItemIcon sx={{ minWidth: 36, color: active ? 'primary.main' : 'text.secondary' }}>
                <Icon size={19} />
              </ListItemIcon>
              <ListItemText
                primary={label}
                primaryTypographyProps={{ fontSize: 14, fontWeight: active ? 600 : 500 }}
              />
            </ListItemButton>
          );
        })}
      </List>

      <Divider sx={{ mx: 2 }} />
      <Box sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 1.25 }}>
        <Avatar
          sx={{
            width: 36,
            height: 36,
            bgcolor: 'primary.main',
            fontSize: 13,
            fontWeight: 700,
          }}
        >
          {initials}
        </Avatar>
        <Box sx={{ flexGrow: 1, minWidth: 0 }}>
          <Typography variant="body2" fontWeight={600} noWrap>
            {user ? `${user.first_name} ${user.last_name}` : 'User'}
          </Typography>
          <Typography variant="caption" color="text.secondary" noWrap display="block">
            {user?.email}
          </Typography>
        </Box>
        <Tooltip title="Log out">
          <IconButton onClick={handleLogout} size="small" aria-label="logout">
            <LogOut size={18} />
          </IconButton>
        </Tooltip>
      </Box>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh', bgcolor: 'background.default' }}>
      {isMobile && (
        <AppBar
          position="fixed"
          elevation={0}
          sx={{
            bgcolor: 'rgba(255,255,255,0.92)',
            backdropFilter: 'blur(8px)',
            borderBottom: '1px solid',
            borderColor: 'divider',
            color: 'text.primary',
          }}
        >
          <Toolbar>
            <IconButton edge="start" onClick={() => setMobileOpen(true)} sx={{ mr: 1.5 }} aria-label="open menu">
              <Menu size={22} />
            </IconButton>
            <Typography variant="h6" fontWeight={800}>
              Skill<span style={{ color: '#6D28D9' }}>Match</span>
            </Typography>
          </Toolbar>
        </AppBar>
      )}

      <Box component="nav" sx={{ width: { md: DRAWER_WIDTH }, flexShrink: { md: 0 } }}>
        {isMobile ? (
          <Drawer
            variant="temporary"
            open={mobileOpen}
            onClose={() => setMobileOpen(false)}
            ModalProps={{ keepMounted: true }}
            sx={{ '& .MuiDrawer-paper': { width: DRAWER_WIDTH, border: 'none' } }}
          >
            {drawerContent}
          </Drawer>
        ) : (
          <Drawer
            variant="permanent"
            open
            sx={{
              '& .MuiDrawer-paper': {
                width: DRAWER_WIDTH,
                boxSizing: 'border-box',
                borderRight: '1px solid #E2E8F0',
              },
            }}
          >
            {drawerContent}
          </Drawer>
        )}
      </Box>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          width: { md: `calc(100% - ${DRAWER_WIDTH}px)` },
          pt: { xs: 9, md: 3.5 },
          pb: 5,
          px: { xs: 2, sm: 3, md: 4 },
          maxWidth: 1400,
          mx: 'auto',
        }}
      >
        {children}
      </Box>
    </Box>
  );
}
