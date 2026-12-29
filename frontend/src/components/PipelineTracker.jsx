import React from 'react';
import { CheckCircle2, Clock, AlertCircle, Loader2, Play } from 'lucide-react';

export default function PipelineTracker({ steps = [], currentStep = 0, isRunning = false }) {
  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle2 size={15} color="#10b981" />;
      case 'running':
        return <Loader2 size={15} color="var(--accent-cyan)" className="pulse-active" style={{ animation: 'spin 1.5s linear infinite' }} />;
      case 'failed':
        return <AlertCircle size={15} color="#ef4444" />;
      default:
        return <Clock size={15} color="var(--text-muted)" />;
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'completed':
        return <span className="badge badge-success" style={{ fontSize: '0.625rem' }}>Done</span>;
      case 'running':
        return <span className="badge badge-cyan" style={{ fontSize: '0.625rem' }}>Active</span>;
      case 'failed':
        return <span className="badge badge-warning" style={{ fontSize: '0.625rem' }}>Error</span>;
      default:
        return <span className="badge badge-outline" style={{ fontSize: '0.625rem' }}>Pending</span>;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Header */}
      <div style={{
        padding: '12px 16px',
        background: 'var(--bg-primary)',
        borderBottom: '1px solid var(--border-color)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-primary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          Pipeline Lifecycle
        </span>
        <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
          {currentStep}/11 Steps
        </span>
      </div>

      {/* Steps List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '12px 8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        {steps.map((step) => {
          const isActive = step.status === 'running';

          return (
            <div
              key={step.step_id}
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: '10px',
                padding: '10px 12px',
                borderRadius: '6px',
                background: isActive ? 'var(--bg-card)' : 'transparent',
                border: `1px solid ${isActive ? 'var(--accent-cyan-glow)' : 'transparent'}`,
                transition: 'all 0.15s ease',
              }}
            >
              <div style={{ marginTop: '2px' }}>
                {getStatusIcon(step.status)}
              </div>

              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px' }}>
                  <span style={{
                    fontSize: '0.775rem',
                    fontWeight: isActive ? 700 : 500,
                    color: isActive ? 'var(--accent-cyan)' : 'var(--text-primary)',
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis'
                  }}>
                    {step.step_id}. {step.name}
                  </span>
                  {getStatusBadge(step.status)}
                </div>

                {step.detail && (
                  <div style={{
                    fontSize: '0.675rem',
                    color: 'var(--text-muted)',
                    marginTop: '3px',
                    lineHeight: 1.3,
                    wordBreak: 'break-word'
                  }}>
                    {step.detail}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
