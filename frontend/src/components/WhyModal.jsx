import React from 'react';
import { X, HelpCircle, CheckCircle2, ShieldCheck, Cpu, ArrowRight } from 'lucide-react';

export default function WhyModal({ isOpen, onClose, data }) {
  if (!isOpen || !data) return null;

  const {
    title = 'Why DISSECT made this conclusion',
    short_label = 'Static Evidence',
    description = '',
    why = '',
    evidence = '',
    facts = [],
    confidence = 'High (Statically Provable)',
    source_location = null,
  } = data;

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      zIndex: 1000,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(6px)',
      padding: '20px',
    }}>
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '14px',
        width: '100%',
        maxWidth: '560px',
        boxShadow: '0 20px 50px rgba(0, 0, 0, 0.5), 0 0 30px rgba(0, 240, 255, 0.1)',
        overflow: 'hidden',
        animation: 'scaleIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
      }}>
        {/* Header */}
        <div style={{
          padding: '18px 24px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--bg-secondary)',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '32px',
              height: '32px',
              borderRadius: '8px',
              background: 'var(--accent-cyan-dim)',
              border: '1px solid var(--accent-cyan-glow)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'var(--accent-cyan)',
            }}>
              <HelpCircle size={18} />
            </div>
            <div>
              <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>
                {title}
              </h3>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                Evidence & Provenance Breakdown
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-muted)',
              cursor: 'pointer',
              padding: '6px',
              borderRadius: '6px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Body */}
        <div style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
          {/* Main Why Explanation */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--accent-cyan)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '6px' }}>
              Why did DISSECT do this?
            </div>
            <p style={{ fontSize: '0.9rem', color: 'var(--text-primary)', lineHeight: 1.6, margin: 0 }}>
              {why || description || 'Statically deduced from AST structure without dynamic execution.'}
            </p>
          </div>

          {/* Static Facts / Evidence */}
          {(evidence || (facts && facts.length > 0)) && (
            <div style={{
              padding: '14px 16px',
              background: 'var(--bg-secondary)',
              border: '1px solid var(--border-color)',
              borderRadius: '8px',
            }}>
              <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '8px' }}>
                Statically Verified Evidence
              </div>
              {evidence && (
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', marginBottom: facts && facts.length > 0 ? '8px' : 0 }}>
                  <CheckCircle2 size={15} color="var(--status-success)" style={{ marginTop: '2px', flexShrink: 0 }} />
                  <span style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                    {evidence}
                  </span>
                </div>
              )}
              {facts && facts.map((fact, idx) => (
                <div key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', marginTop: '6px' }}>
                  <CheckCircle2 size={15} color="var(--status-success)" style={{ marginTop: '2px', flexShrink: 0 }} />
                  <span style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                    {fact}
                  </span>
                </div>
              ))}
            </div>
          )}

          {/* Non-Execution Safety Guarantee */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            padding: '10px 14px',
            borderRadius: '8px',
            background: 'rgba(16, 185, 129, 0.08)',
            border: '1px solid rgba(16, 185, 129, 0.25)',
            fontSize: '0.78rem',
            color: 'var(--status-success)',
          }}>
            <ShieldCheck size={16} style={{ flexShrink: 0 }} />
            <span>
              <strong>Zero-Execution Invariant:</strong> Evaluated purely via static AST analysis and abstract constant folding. Code was never executed.
            </span>
          </div>
        </div>

        {/* Footer */}
        <div style={{
          padding: '14px 24px',
          borderTop: '1px solid var(--border-color)',
          background: 'var(--bg-secondary)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            Confidence: <strong style={{ color: 'var(--accent-cyan)' }}>{confidence}</strong>
          </span>
          <button
            onClick={onClose}
            className="btn btn-primary"
            style={{ padding: '7px 18px', fontSize: '0.82rem' }}
          >
            Got it
          </button>
        </div>
      </div>
    </div>
  );
}
