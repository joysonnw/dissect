import React, { useState, useEffect } from 'react';
import {
  History, Search, RefreshCw, ArrowRight, Download,
  Clock, AlertCircle, FileCode
} from 'lucide-react';
import { getAnalysisHistory, getReportDownloadUrl } from '../services/api';

export default function HistoryPage({ onOpenAnalysis }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');

  const loadHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getAnalysisHistory();
      setHistory(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Failed to load analysis history');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const filtered = history.filter(item => {
    if (!searchTerm.trim()) return true;
    const q = searchTerm.toLowerCase();
    return (
      (item.filename || '').toLowerCase().includes(q) ||
      (item.analysis_id || '').toLowerCase().includes(q)
    );
  });

  const formatTime = (ts) => {
    if (!ts) return 'Today';
    try {
      const d = new Date(typeof ts === 'number' && ts < 10000000000 ? ts * 1000 : ts);
      const now = new Date();
      const diffHours = (now - d) / (1000 * 60 * 60);
      if (diffHours < 24) return 'Today';
      if (diffHours < 48) return 'Yesterday';
      return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
    } catch {
      return 'Recent';
    }
  };

  const getStatusBadge = (confidencePct) => {
    if (confidencePct >= 80) {
      return { label: 'Reconstructed', color: 'var(--status-success)', bg: 'rgba(16, 185, 129, 0.1)' };
    } else if (confidencePct >= 40) {
      return { label: 'Partial recovery', color: 'var(--status-warning)', bg: 'rgba(245, 158, 11, 0.1)' };
    } else {
      return { label: 'Normalized', color: 'var(--accent-cyan)', bg: 'rgba(0, 240, 255, 0.1)' };
    }
  };

  return (
    <div style={{ height: '100%', overflowY: 'auto', padding: '36px 40px' }}>
      <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
        
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h1 style={{ fontSize: '1.7rem', fontWeight: 900, letterSpacing: '-0.03em', marginBottom: '4px' }}>
              Recent Analyses
            </h1>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', margin: 0 }}>
              Past static deobfuscation sessions and summaries.
            </p>
          </div>

          <button
            onClick={loadHistory}
            disabled={loading}
            className="btn btn-secondary"
            style={{ padding: '6px 12px', fontSize: '0.8rem', gap: '5px' }}
          >
            <RefreshCw size={13} style={{ animation: loading ? 'spin 1.2s linear infinite' : 'none' }} />
            Refresh
          </button>
        </div>

        {/* Search */}
        {history.length > 3 && (
          <div style={{ position: 'relative' }}>
            <Search size={15} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
            <input
              type="text"
              placeholder="Search by filename or ID..."
              value={searchTerm}
              onChange={e => setSearchTerm(e.target.value)}
              style={{
                width: '100%',
                padding: '9px 14px 9px 36px',
                borderRadius: '8px',
                background: 'var(--bg-card)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-primary)',
                fontSize: '0.84rem',
                outline: 'none',
              }}
            />
          </div>
        )}

        {/* List */}
        {loading && history.length === 0 ? (
          <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
            <RefreshCw size={24} style={{ animation: 'spin 1.2s linear infinite', marginBottom: '10px' }} />
            <p style={{ fontSize: '0.86rem', margin: 0 }}>Loading history…</p>
          </div>
        ) : error ? (
          <div style={{
            padding: '16px', background: 'var(--status-error-bg)', border: '1px solid rgba(239,68,68,0.3)',
            borderRadius: '8px', color: 'var(--status-error)', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.86rem'
          }}>
            <AlertCircle size={16} />
            {error}
          </div>
        ) : filtered.length === 0 ? (
          <div style={{
            background: 'var(--bg-card)', border: '1px solid var(--border-color)',
            borderRadius: '10px', padding: '48px 24px', textAlign: 'center'
          }}>
            <History size={36} color="var(--text-muted)" style={{ marginBottom: '12px' }} />
            <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '6px' }}>
              {searchTerm ? 'No matching records' : 'No analyses yet'}
            </h3>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.82rem', margin: 0 }}>
              Analyze a file to see its history recorded here.
            </p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {filtered.map(item => {
              const status = getStatusBadge(item.confidence_pct || 80);
              return (
                <div
                  key={item.analysis_id}
                  onClick={() => onOpenAnalysis(item.analysis_id)}
                  style={{
                    background: 'var(--bg-card)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '8px',
                    padding: '14px 18px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    cursor: 'pointer',
                    transition: 'border-color 0.15s ease',
                  }}
                  onMouseEnter={e => e.currentTarget.style.borderColor = 'var(--accent-cyan)'}
                  onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <FileCode size={18} color="var(--accent-cyan)" />
                    <div>
                      <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                        {item.filename || 'sample.py'}
                      </div>
                      <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                        {formatTime(item.created_at)}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <span style={{
                      fontSize: '0.72rem', fontWeight: 700, padding: '3px 8px', borderRadius: '4px',
                      background: status.bg, color: status.color,
                    }}>
                      {status.label}
                    </span>
                    <ArrowRight size={14} color="var(--text-muted)" />
                  </div>
                </div>
              );
            })}
          </div>
        )}

      </div>
    </div>
  );
}
