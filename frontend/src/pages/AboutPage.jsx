import React, { useState } from 'react';
import {
  ShieldCheck, Lock, Binary, Cpu, Terminal,
  Sparkles, Database, BarChart3, FileText, BookOpen,
  ArrowRight, CheckCircle2
} from 'lucide-react';

export default function AboutPage({ initialTab = 'about', onStartAnalyze, onNavigate }) {
  const [activeSubTab, setActiveSubTab] = useState(initialTab); // 'about' | 'how' | 'research'

  return (
    <div style={{ height: '100%', overflowY: 'auto', padding: '36px 40px' }}>
      <div style={{ maxWidth: '880px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '28px' }}>
        
        {/* Header Navigation */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '16px' }}>
          <div>
            <h1 style={{ fontSize: '1.8rem', fontWeight: 900, letterSpacing: '-0.03em', margin: 0 }}>
              About DISSECT
            </h1>
          </div>

          {/* Subtabs */}
          <div style={{ display: 'flex', gap: '6px' }}>
            {[
              { id: 'about',    label: 'About DISSECT' },
              { id: 'how',      label: 'How It Works' },
              { id: 'research', label: 'Research' },
            ].map(({ id, label }) => (
              <button
                key={id}
                onClick={() => setActiveSubTab(id)}
                className={`nav-item ${activeSubTab === id ? 'active' : ''}`}
                style={{ padding: '6px 14px', fontSize: '0.82rem', fontWeight: 600 }}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* ── SUBTAB 1: ABOUT DISSECT ── */}
        {activeSubTab === 'about' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
            <p style={{ fontSize: '1.05rem', color: 'var(--text-secondary)', lineHeight: 1.6, margin: 0 }}>
              DISSECT is an AI-assisted static Python deobfuscation and semantic reconstruction system designed to help users understand what obfuscated programs are doing — safely, without executing untrusted code.
            </p>

            {/* Philosophy Box */}
            <div style={{
              background: 'var(--bg-card)',
              border: '1px solid var(--border-color)',
              borderRadius: '10px',
              padding: '24px',
            }}>
              <h2 style={{ fontSize: '1.05rem', fontWeight: 800, marginBottom: '10px' }}>
                Core Philosophy: Simple Outside, Sophisticated Inside
              </h2>
              <p style={{ fontSize: '0.9rem', color: 'var(--text-primary)', lineHeight: 1.6, margin: 0 }}>
                Traditional reverse engineering tools inundate users with raw compiler dumps — AST IDs, basic blocks, SSA forms, and complex graph metrics. DISSECT hides this compiler complexity behind a clean, human-readable narrative while keeping deep verifiable proofs accessible on demand.
              </p>
            </div>

            {/* Safety Guarantee */}
            <div style={{
              background: 'rgba(16, 185, 129, 0.06)',
              border: '1px solid rgba(16, 185, 129, 0.25)',
              borderRadius: '10px',
              padding: '20px',
              display: 'flex',
              gap: '16px',
            }}>
              <Lock size={24} color="var(--status-success)" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <h3 style={{ fontSize: '0.95rem', fontWeight: 800, color: 'var(--status-success)', marginBottom: '4px' }}>
                  Zero-Execution Safety Model
                </h3>
                <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                  All analysis and constant reductions operate strictly through static abstract interpretation and syntax tree folding. Neither the obfuscated code nor any extracted payloads are ever executed on your system or the server.
                </p>
              </div>
            </div>

            <div style={{ textAlign: 'center', marginTop: '10px' }}>
              <button
                onClick={onStartAnalyze}
                className="btn btn-primary pulse-active"
                style={{ padding: '12px 28px', fontSize: '0.95rem' }}
              >
                Start Analyzing Code
              </button>
            </div>
          </div>
        )}

        {/* ── SUBTAB 2: HOW IT WORKS ── */}
        {activeSubTab === 'how' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <p style={{ fontSize: '0.95rem', color: 'var(--text-secondary)', lineHeight: 1.6, margin: 0 }}>
              DISSECT combines rigorous static program analysis with neural semantic interpretation in a 4-tier verification architecture:
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {[
                {
                  step: '1',
                  title: 'Static Expression Evaluation & Payload Extraction',
                  desc: 'A restricted abstract interpreter statically evaluates deterministic integer math, XOR operations, string joins, and Base64/Hex encodings without running code.',
                },
                {
                  step: '2',
                  title: 'Structural Fixed-Point Reconstruction',
                  desc: 'Iteratively simplifies AST nodes, unwraps exec() and dynamic lambda loaders, prunes dead branches, and integrates nested payloads into the program AST.',
                },
                {
                  step: '3',
                  title: 'Semantic Role Inference',
                  desc: 'Inspects call graphs and input/output relationships to explain the program in plain English and map recovered function purposes.',
                },
                {
                  step: '4',
                  title: 'Multi-Tier Confidence Calibration',
                  desc: 'Assesses syntax validity, structural integrity, and uncertainty to distinguish statically verified facts from inferred meaning.',
                },
              ].map(({ step, title, desc }) => (
                <div key={step} style={{
                  background: 'var(--bg-card)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '8px',
                  padding: '18px 20px',
                  display: 'flex',
                  gap: '16px',
                }}>
                  <div style={{
                    width: '28px', height: '28px', borderRadius: '50%',
                    background: 'var(--accent-cyan-dim)', color: 'var(--accent-cyan)',
                    fontSize: '0.8rem', fontWeight: 800,
                    display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0
                  }}>
                    {step}
                  </div>
                  <div>
                    <h3 style={{ fontSize: '0.92rem', fontWeight: 800, margin: '0 0 4px 0' }}>{title}</h3>
                    <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>{desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ── SUBTAB 3: RESEARCH ── */}
        {activeSubTab === 'research' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <div>
              <h2 style={{ fontSize: '1.1rem', fontWeight: 800, marginBottom: '6px' }}>
                Research & Benchmarking Tools
              </h2>
              <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)', margin: 0 }}>
                Explore datasets, ablation studies, benchmark results, and project evaluation reports.
              </p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '14px' }}>
              {[
                {
                  id: 'dataset',
                  title: 'Dataset Explorer',
                  icon: Database,
                  color: 'var(--accent-cyan)',
                  desc: 'Inspect curated obfuscated Python samples across multiple transformation tiers.',
                },
                {
                  id: 'ablation',
                  title: 'Ablation Study',
                  icon: BarChart3,
                  color: '#c084fc',
                  desc: 'Empirical benchmark comparing raw LLM vs static deobfuscation pipelines.',
                },
                {
                  id: 'reports',
                  title: 'Reports & Rubric',
                  icon: FileText,
                  color: 'var(--status-success)',
                  desc: 'View comprehensive academic evaluation rubrics, methodology, and generated reports.',
                },
                {
                  id: 'docs',
                  title: 'Technical Documentation',
                  icon: BookOpen,
                  color: '#3b82f6',
                  desc: 'In-depth architecture references, API schemas, and grammar rules.',
                },
              ].map(({ id, title, icon: Icon, color, desc }) => (
                <div
                  key={id}
                  onClick={() => onNavigate(id)}
                  style={{
                    background: 'var(--bg-card)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '10px',
                    padding: '20px',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                  }}
                  onMouseEnter={e => {
                    e.currentTarget.style.borderColor = color;
                    e.currentTarget.style.transform = 'translateY(-2px)';
                  }}
                  onMouseLeave={e => {
                    e.currentTarget.style.borderColor = 'var(--border-color)';
                    e.currentTarget.style.transform = 'none';
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
                      <div style={{
                        width: '32px', height: '32px', borderRadius: '6px',
                        background: `${color}15`, border: `1px solid ${color}30`,
                        display: 'flex', alignItems: 'center', justifyContent: 'center', color
                      }}>
                        <Icon size={16} />
                      </div>
                      <h3 style={{ fontSize: '0.92rem', fontWeight: 800, margin: 0 }}>{title}</h3>
                    </div>
                    <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', lineHeight: 1.5, margin: 0 }}>
                      {desc}
                    </p>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px', color, fontSize: '0.78rem', fontWeight: 700, marginTop: '16px' }}>
                    Open {title}
                    <ArrowRight size={12} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
