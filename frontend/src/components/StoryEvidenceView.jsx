import React, { useState } from 'react';
import { ShieldCheck, HelpCircle, CheckCircle2, AlertTriangle, FileCode, Check, ArrowRight } from 'lucide-react';
import WhyModal from './WhyModal';

export default function StoryEvidenceView({ evidenceItems, behaviorInfo, iocInfo, confidenceInfo }) {
  const [activeWhyData, setActiveWhyData] = useState(null);

  const items = evidenceItems || [];

  return (
    <div style={{ padding: '24px 36px', maxWidth: '1000px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* ── Header ── */}
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '12px',
        padding: '20px 24px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
          <ShieldCheck size={20} color="var(--accent-cyan)" />
          <h2 style={{ fontSize: '1.1rem', fontWeight: 800, margin: 0 }}>
            Evidence & Static Deduction System
          </h2>
        </div>
        <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', margin: 0, lineHeight: 1.5 }}>
          Every major conclusion reached by DISSECT is grounded in verifiable Abstract Syntax Tree evidence.
          Submitted and decoded code is strictly analyzed without execution.
        </p>
      </div>

      {/* ── Granular Evidence Items ── */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
        {items.map((item, idx) => (
          <div
            key={idx}
            style={{
              background: 'var(--bg-card)',
              border: '1px solid var(--border-color)',
              borderRadius: '10px',
              padding: '18px 22px',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle2 size={16} color="var(--status-success)" />
                <h3 style={{ fontSize: '0.95rem', fontWeight: 700, margin: 0 }}>
                  {item.title}
                </h3>
              </div>

              <button
                onClick={() => setActiveWhyData(item)}
                className="btn btn-secondary"
                style={{ padding: '4px 10px', fontSize: '0.74rem', gap: '4px' }}
              >
                <HelpCircle size={12} />
                Why?
              </button>
            </div>

            <div style={{ fontSize: '0.88rem', color: 'var(--text-primary)', lineHeight: 1.5 }}>
              {item.conclusion}
            </div>

            {/* Facts list */}
            {item.facts && item.facts.length > 0 && (
              <div style={{
                background: 'var(--bg-secondary)',
                border: '1px solid var(--border-color)',
                borderRadius: '6px',
                padding: '10px 14px',
                display: 'flex',
                flexDirection: 'column',
                gap: '6px',
              }}>
                {item.facts.map((fact, fIdx) => (
                  <div key={fIdx} style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
                    <Check size={12} color="var(--status-success)" style={{ marginTop: '3px', flexShrink: 0 }} />
                    <span>{fact}</span>
                  </div>
                ))}
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.74rem', color: 'var(--text-muted)' }}>
              <span>Confidence: <strong style={{ color: 'var(--status-success)' }}>{item.confidence}</strong></span>
              <span style={{ fontFamily: 'var(--font-mono)' }}>Derived from AST topology</span>
            </div>
          </div>
        ))}
      </div>

      {/* ── Fact vs Inference Distinction Card ── */}
      <div style={{
        background: 'var(--bg-secondary)',
        border: '1px solid var(--border-color)',
        borderRadius: '10px',
        padding: '18px 22px',
      }}>
        <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '8px' }}>
          Strict Fact vs. Inference Separation
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '14px', fontSize: '0.82rem' }}>
          <div>
            <span style={{ color: 'var(--status-success)', fontWeight: 700 }}>● Statically Proven Facts: </span>
            <span style={{ color: 'var(--text-secondary)' }}>
              Decoded byte values, inner AST nodes, and API call signatures are exact and deterministic.
            </span>
          </div>
          <div>
            <span style={{ color: 'var(--accent-cyan)', fontWeight: 700 }}>● Inferred Semantic Roles: </span>
            <span style={{ color: 'var(--text-secondary)' }}>
              Variable renaming and high-level purpose summaries are inferred from data flow and standard coding patterns.
            </span>
          </div>
        </div>
      </div>

      {/* Why Modal */}
      <WhyModal
        isOpen={Boolean(activeWhyData)}
        onClose={() => setActiveWhyData(null)}
        data={activeWhyData}
      />
    </div>
  );
}
