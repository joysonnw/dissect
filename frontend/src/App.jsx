import React, { useState, useEffect } from 'react';
import {
  Shield, Terminal, History, Info, Settings,
  Sun, Moon, Radio
} from 'lucide-react';
import Home from './pages/Home';
import Analyze from './pages/Analyze';
import AnalysisWorkspace from './pages/AnalysisWorkspace';
import HistoryPage from './pages/HistoryPage';
import AboutPage from './pages/AboutPage';
import MonitorPage from './pages/MonitorPage';
import AblationDashboard from './pages/AblationDashboard';
import DatasetExplorer from './pages/DatasetExplorer';
import ReportsView from './pages/ReportsView';
import DocumentationView from './pages/DocumentationView';
import SettingsModal from './components/SettingsModal';

export default function App() {
  const [route, setRoute] = useState({ page: 'home', params: {} });
  const [theme, setTheme] = useState(() => localStorage.getItem('dissect_theme') || 'dark');
  const [settingsOpen, setSettingsOpen] = useState(false);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('dissect_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(t => t === 'dark' ? 'light' : 'dark');
  };

  const navigate = (page, params = {}) => {
    setRoute({ page, params });
  };

  const primaryNav = [
    { id: 'analyze', label: 'Analyze', icon: Terminal },
    { id: 'monitor', label: 'Monitor', icon: Radio },
    { id: 'history', label: 'History', icon: History },
    { id: 'about',   label: 'About',   icon: Info },
  ];

  const renderPage = () => {
    switch (route.page) {
      case 'home':
        return (
          <Home
            onAnalyze={() => navigate('analyze')}
            onTrySample={(sample) => navigate('analyze', { sample })}
          />
        );
      case 'analyze':
        return (
          <Analyze
            initialSample={route.params?.sample}
            onAnalysisStart={(analysisId, taskId, sourceCode) =>
              navigate('workspace', { analysisId, taskId, sourceCode })
            }
          />
        );
      case 'workspace':
        return (
          <AnalysisWorkspace
            analysisId={route.params?.analysisId}
            taskId={route.params?.taskId}
            sourceCode={route.params?.sourceCode}
            onBack={() => navigate('analyze')}
          />
        );
      case 'history':
        return (
          <HistoryPage
            onOpenAnalysis={(id) => navigate('workspace', { analysisId: id })}
          />
        );
      case 'monitor':
        return (
          <MonitorPage
            onAnalyzeFile={(path) => navigate('analyze', { filePath: path })}
            onOpenAnalysis={(id) => navigate('workspace', { analysisId: id })}
          />
        );
      case 'about':
        return (
          <AboutPage
            initialTab={route.params?.tab || 'about'}
            onStartAnalyze={() => navigate('analyze')}
            onNavigate={(p, pr) => navigate(p, pr)}
          />
        );
      case 'dataset':
        return <DatasetExplorer onSelectSampleForAnalysis={(s) => navigate('analyze', { sample: s })} />;
      case 'ablation':
        return <AblationDashboard />;
      case 'reports':
        return <ReportsView currentAnalysisId={null} />;
      case 'docs':
        return <DocumentationView />;
      default:
        return <Home onAnalyze={() => navigate('analyze')} onTrySample={(s) => navigate('analyze', { sample: s })} />;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw', overflow: 'hidden', background: 'var(--bg-primary)', color: 'var(--text-primary)' }}>
      
      {/* ── Global Header (Minimal Navigation) ── */}
      <header style={{
        height: '56px',
        borderBottom: '1px solid var(--border-color)',
        background: 'var(--bg-card)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 24px',
        zIndex: 50,
        flexShrink: 0,
      }}>
        {/* Brand */}
        <div onClick={() => navigate('home')} style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer' }}>
          <div style={{
            width: '30px', height: '30px', borderRadius: '7px',
            background: 'linear-gradient(135deg, rgba(0,240,255,0.15) 0%, rgba(168,85,247,0.15) 100%)',
            border: '1px solid var(--accent-cyan)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <Shield size={16} color="var(--accent-cyan)" />
          </div>
          <span style={{ fontSize: '1.05rem', fontWeight: 900, letterSpacing: '0.04em', fontFamily: 'var(--font-display)' }}>
            DISSECT
          </span>
        </div>

        {/* Primary Nav Links */}
        <nav style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          {primaryNav.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => navigate(id)}
              className={`nav-item ${route.page === id ? 'active' : ''}`}
              style={{ padding: '7px 16px', fontSize: '0.85rem' }}
            >
              <Icon size={14} />
              {label}
            </button>
          ))}
        </nav>

        {/* Settings Icon */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={() => setSettingsOpen(true)}
            className="btn btn-secondary"
            style={{ padding: '7px 10px', borderRadius: '6px' }}
            title="Settings"
          >
            <Settings size={15} />
          </button>
        </div>
      </header>

      {/* ── Main Content ── */}
      <main style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
        {renderPage()}
      </main>

      {/* ── Single Footer Safety Notice ── */}
      <footer style={{
        height: '24px', borderTop: '1px solid var(--border-color)',
        background: 'var(--bg-primary)', display: 'flex', alignItems: 'center',
        justifyContent: 'center', padding: '0 16px',
        fontSize: '0.68rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', flexShrink: 0
      }}>
        <span>Static analysis only • Submitted code is never executed</span>
      </footer>

      {/* ── Settings Modal ── */}
      <SettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        theme={theme}
        onToggleTheme={toggleTheme}
      />
    </div>
  );
}
