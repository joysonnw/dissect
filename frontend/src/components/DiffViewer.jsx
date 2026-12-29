import React, { useState } from 'react';
import { Columns, Copy, Check, Eye, EyeOff, ShieldCheck, Sparkles } from 'lucide-react';

export default function DiffViewer({ obfuscatedCode, reconstructedCode, referenceCode, hasReference }) {
  const [copied, setCopied] = useState(false);
  const [showReference, setShowReference] = useState(hasReference);

  const handleCopy = () => {
    navigator.clipboard.writeText(reconstructedCode || '');
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Determine grid columns based on reference pane availability
  const gridColumns = (hasReference && showReference) ? '1fr 1fr 1fr' : '1fr 1fr';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Diff Controls Header */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '8px 16px',
        background: 'var(--bg-primary)',
        borderBottom: '1px solid var(--border-color)',
        fontSize: '0.8rem'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontWeight: 600, color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Columns size={15} color="var(--accent-cyan)" />
            Code Reconstruction Diff
          </span>
          {hasReference ? (
            <button
              onClick={() => setShowReference(!showReference)}
              className="btn btn-secondary"
              style={{ padding: '4px 10px', fontSize: '0.725rem' }}
            >
              {showReference ? <EyeOff size={13} /> : <Eye size={13} />}
              {showReference ? 'Hide Reference Pane' : 'Show Reference Pane'}
            </button>
          ) : (
            <span className="badge badge-outline" style={{ fontSize: '0.675rem' }}>
              Unseen Sample (Reference Unavailable)
            </span>
          )}
        </div>

        <button
          onClick={handleCopy}
          className="btn btn-secondary"
          style={{ padding: '4px 10px', fontSize: '0.725rem' }}
        >
          {copied ? <Check size={13} color="#10b981" /> : <Copy size={13} />}
          {copied ? 'Copied' : 'Copy Reconstructed Code'}
        </button>
      </div>

      {/* 2 or 3 Column Side-by-Side Panes */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: gridColumns,
        gap: '12px',
        padding: '16px',
        flex: 1,
        overflow: 'hidden'
      }}>
        {/* Pane 1: Obfuscated Input */}
        <div className="diff-pane">
          <div className="diff-header" style={{ borderLeft: '3px solid var(--status-warning)' }}>
            <span>Obfuscated Input Code</span>
            <span className="badge badge-warning" style={{ fontSize: '0.65rem' }}>Source Input</span>
          </div>
          <pre className="diff-code" style={{ background: 'var(--bg-secondary)', color: 'var(--text-secondary)' }}>
            <code>{obfuscatedCode || '# No input code loaded.'}</code>
          </pre>
        </div>

        {/* Pane 2: Reconstructed Candidate */}
        <div className="diff-pane">
          <div className="diff-header" style={{ borderLeft: '3px solid var(--accent-cyan)' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Sparkles size={13} color="var(--accent-cyan)" />
              Reconstructed Code
            </span>
            <span className="badge badge-cyan" style={{ fontSize: '0.65rem' }}>AI Recovered</span>
          </div>
          <pre className="diff-code" style={{ background: 'var(--bg-secondary)', color: 'var(--text-primary)' }}>
            <code>{reconstructedCode || '# Waiting for analysis run...'}</code>
          </pre>
        </div>

        {/* Pane 3: Ground Truth Reference (Only when available) */}
        {hasReference && showReference && (
          <div className="diff-pane">
            <div className="diff-header" style={{ borderLeft: '3px solid var(--status-success)' }}>
              <span>Ground Truth Reference</span>
              <span className="badge badge-success" style={{ fontSize: '0.65rem' }}>Verified Clean</span>
            </div>
            <pre className="diff-code" style={{ background: 'var(--bg-secondary)', color: 'var(--text-secondary)' }}>
              <code>{referenceCode}</code>
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
