import React, { useState } from 'react';
import { Copy, Check, Download, Code, FileText, Sparkles, Terminal } from 'lucide-react';

export default function StoryCodeView({ reconstructedCode, originalCode, storyInfo }) {
  const [viewMode, setViewMode] = useState('reconstructed'); // 'reconstructed' | 'original'
  const [copied, setCopied] = useState(false);

  const activeCode = viewMode === 'reconstructed' ? (reconstructedCode || '') : (originalCode || '');
  const functions = storyInfo?.what_it_does?.functions || [];

  const handleCopy = () => {
    navigator.clipboard.writeText(activeCode);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    const blob = new Blob([activeCode], { type: 'text/x-python' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = viewMode === 'reconstructed' ? 'deobfuscated_output.py' : 'original_input.py';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={{ padding: '24px 36px', maxWidth: '1100px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* ── Top Bar / Controls ── */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '10px',
        padding: '10px 16px',
      }}>
        {/* Toggle Mode */}
        <div style={{ display: 'flex', gap: '6px' }}>
          <button
            onClick={() => setViewMode('reconstructed')}
            className={viewMode === 'reconstructed' ? 'btn btn-primary' : 'btn btn-secondary'}
            style={{ padding: '6px 14px', fontSize: '0.8rem' }}
          >
            Reconstructed Code
          </button>
          <button
            onClick={() => setViewMode('original')}
            className={viewMode === 'original' ? 'btn btn-primary' : 'btn btn-secondary'}
            style={{ padding: '6px 14px', fontSize: '0.8rem' }}
          >
            Original Obfuscated
          </button>
        </div>

        {/* Actions */}
        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            onClick={handleCopy}
            className="btn btn-secondary"
            style={{ padding: '6px 12px', fontSize: '0.78rem', gap: '6px' }}
          >
            {copied ? <Check size={13} color="var(--status-success)" /> : <Copy size={13} />}
            {copied ? 'Copied' : 'Copy Code'}
          </button>
          <button
            onClick={handleDownload}
            className="btn btn-secondary"
            style={{ padding: '6px 12px', fontSize: '0.78rem', gap: '6px' }}
          >
            <Download size={13} />
            Download .py
          </button>
        </div>
      </div>

      {/* ── Code Display Area ── */}
      <div style={{
        background: 'var(--bg-secondary)',
        border: '1px solid var(--border-color)',
        borderRadius: '10px',
        overflow: 'hidden',
        boxShadow: 'var(--shadow-subtle)',
      }}>
        <div style={{
          padding: '8px 16px',
          background: 'var(--bg-card)',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}>
          <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
            {viewMode === 'reconstructed' ? 'reconstructed_source.py' : 'obfuscated_input.py'}
          </span>
          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            {activeCode.split('\n').length} lines · Python
          </span>
        </div>

        <pre style={{
          margin: 0,
          padding: '20px',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.88rem',
          lineHeight: 1.6,
          color: 'var(--text-primary)',
          overflowX: 'auto',
          minHeight: '260px',
        }}>
          <code>{activeCode}</code>
        </pre>
      </div>

      {/* ── "In Simple Terms" Semantic Explanations ── */}
      {viewMode === 'reconstructed' && functions.length > 0 && (
        <div style={{
          background: 'var(--bg-card)',
          border: '1px solid var(--border-color)',
          borderRadius: '10px',
          padding: '20px 24px',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
            <Sparkles size={16} color="var(--accent-cyan)" />
            <h3 style={{ fontSize: '0.95rem', fontWeight: 800, margin: 0, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
              In Simple Terms: Code Explanation
            </h3>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {functions.map((fn, idx) => (
              <div key={idx} style={{
                background: 'var(--bg-secondary)',
                border: '1px solid var(--border-color)',
                borderRadius: '8px',
                padding: '14px 18px',
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                  <Terminal size={14} color="var(--accent-cyan)" />
                  <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, fontSize: '0.88rem', color: 'var(--accent-cyan)' }}>
                    {fn.name}({fn.inputs ? fn.inputs.map(i => i.name).join(', ') : ''})
                  </span>
                </div>

                <div style={{ fontSize: '0.86rem', color: 'var(--text-primary)', marginBottom: '8px', lineHeight: 1.5 }}>
                  {fn.purpose}
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '10px', fontSize: '0.78rem' }}>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Input: </span>
                    <span style={{ color: 'var(--text-secondary)' }}>
                      {fn.inputs && fn.inputs.length > 0 ? fn.inputs.map(i => i.name).join(', ') : 'None'}
                    </span>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Output: </span>
                    <span style={{ color: 'var(--text-secondary)' }}>{fn.output || 'Standard output'}</span>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-muted)' }}>Operations: </span>
                    <span style={{ color: 'var(--text-secondary)' }}>
                      {fn.operations ? fn.operations.join(' → ') : 'Direct execution'}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
