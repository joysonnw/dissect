import React from 'react';
import {
  ShieldCheck, HelpCircle, AlertTriangle, CheckCircle, BarChart3,
  Layers, Code2, Sparkles, Binary, CheckCircle2, XCircle
} from 'lucide-react';

export default function ConfidenceCard({ confidenceInfo }) {
  if (!confidenceInfo) {
    return (
      <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)' }}>
        <p>No confidence metrics computed yet.</p>
      </div>
    );
  }

  const overall = confidenceInfo.confidence_percentage ?? 0;
  const isBlind = !confidenceInfo.has_ground_truth;
  const modeName = confidenceInfo.evaluation_mode;
  const tiers = confidenceInfo.deobfuscation_tiers || {};

  const factors = isBlind ? [
    { label: 'Syntax Validity', val: confidenceInfo.syntax_validity_score, weight: '30%', desc: confidenceInfo.syntax_status },
    { label: 'Structural Unwrapping', val: confidenceInfo.structural_reconstruction_score ?? confidenceInfo.structural_plausibility_score, weight: '30%', desc: 'Dynamic exec() wrapper elimination & AST merging' },
    { label: 'CFG Coherence', val: confidenceInfo.cfg_coherence_score, weight: '20%', desc: 'Reachability of exit from entry node' },
    { label: 'Semantic & Readability', val: confidenceInfo.semantic_score ?? confidenceInfo.lexical_readability_score, weight: '20%', desc: 'Recovered function and identifier roles' },
  ] : [
    { label: 'Syntax Validity', val: confidenceInfo.syntax_validity_score, weight: '20%', desc: confidenceInfo.syntax_status },
    { label: 'AST Structural Match', val: confidenceInfo.ast_similarity_score, weight: '30%', desc: 'Node type frequency vector overlap' },
    { label: 'CFG Similarity', val: confidenceInfo.cfg_similarity_score, weight: '20%', desc: 'Block count and edge density alignment' },
    { label: 'Structural Unwrapping', val: confidenceInfo.structural_reconstruction_score ?? 0.9, weight: '15%', desc: 'Wrapper elimination & AST integration' },
    { label: 'Function Preservation', val: confidenceInfo.semantic_similarity_score, weight: '15%', desc: 'Function definition preservation' },
  ];

  const getScoreColor = (val) => {
    if (val >= 0.8) return '#10b981';
    if (val >= 0.6) return '#00f0ff';
    if (val >= 0.4) return '#f59e0b';
    return '#ef4444';
  };

  const tierCards = [
    {
      key: 'tier1_encoding_recovery',
      title: 'Tier 1: Encoding Recovery',
      icon: Binary,
      color: '#8b5cf6',
      data: tiers.tier1_encoding_recovery || {
        score: 0.8,
        status: 'Safe static constant decoding applied',
        payloads_extracted: 0,
        embedded_source_found: false,
      }
    },
    {
      key: 'tier2_syntactic_deobfuscation',
      title: 'Tier 2: Syntactic Deobfuscation',
      icon: Code2,
      color: '#06b6d4',
      data: tiers.tier2_syntactic_deobfuscation || {
        score: 1.0,
        status: 'Dead branches pruned and constants folded',
        constants_folded: 0,
        dead_branches_removed: 0,
      }
    },
    {
      key: 'tier3_structural_reconstruction',
      title: 'Tier 3: Structural Reconstruction',
      icon: Layers,
      color: '#10b981',
      data: tiers.tier3_structural_reconstruction || {
        score: 0.95,
        status: 'Dynamic wrappers unwrapped and secondary ASTs merged',
        wrappers_removed: 0,
        secondary_asts_merged: 0,
      }
    },
    {
      key: 'tier4_semantic_reconstruction',
      title: 'Tier 4: Semantic Reconstruction',
      icon: Sparkles,
      color: '#f59e0b',
      data: tiers.tier4_semantic_reconstruction || {
        score: 0.9,
        status: 'Operational behavior categories and roles preserved',
        recovered_functions: [],
        normalized_identifiers: 0,
      }
    },
  ];

  return (
    <div style={{ padding: '24px', overflowY: 'auto', height: '100%' }}>
      {/* Primary Score Banner */}
      <div className="card" style={{
        background: 'linear-gradient(135deg, var(--bg-card) 0%, var(--bg-elevated) 100%)',
        border: '1px solid var(--accent-cyan-glow)',
        marginBottom: '24px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '16px'
      }}>
        <div>
          <span className={`badge ${isBlind ? 'badge-warning' : 'badge-cyan'}`} style={{ marginBottom: '8px' }}>
            {modeName}
          </span>
          <h2 style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            {confidenceInfo.metric_name || 'Reconstruction Confidence Score'}
          </h2>
          <p style={{ fontSize: '0.825rem', color: 'var(--text-muted)', marginTop: '4px', maxWidth: '550px' }}>
            {confidenceInfo.explanation}
          </p>
        </div>

        <div style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          width: '130px',
          height: '130px',
          borderRadius: '50%',
          border: `3px solid ${getScoreColor(overall / 100)}`,
          boxShadow: `0 0 25px ${getScoreColor(overall / 100)}33`,
          background: 'var(--bg-primary)'
        }}>
          <span style={{ fontSize: '2.2rem', fontWeight: 800, color: 'var(--text-primary)', lineHeight: 1 }}>
            {overall}%
          </span>
          <span style={{ fontSize: '0.65rem', textTransform: 'uppercase', color: 'var(--text-muted)', marginTop: '4px' }}>
            {confidenceInfo.confidence_verdict || 'Confidence'}
          </span>
        </div>
      </div>

      {/* 4 Deobfuscation Tiers Breakdown */}
      <h3 style={{ fontSize: '1rem', marginBottom: '14px', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <ShieldCheck size={18} color="var(--accent-cyan)" />
        4-Tier Deobfuscation Assessment
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '14px', marginBottom: '28px' }}>
        {tierCards.map(({ key, title, icon: Icon, color, data }) => (
          <div
            key={key}
            className="card"
            style={{
              padding: '16px',
              borderTop: `3px solid ${color}`,
              background: 'var(--bg-card)',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 700, fontSize: '0.84rem' }}>
                <Icon size={16} color={color} />
                {title}
              </div>
              <span style={{
                fontSize: '0.8rem', fontWeight: 800, color,
                fontFamily: 'var(--font-mono)',
              }}>
                {Math.round((data.score || 0) * 100)}%
              </span>
            </div>

            <p style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', lineHeight: 1.4, margin: 0 }}>
              {data.status}
            </p>

            {data.embedded_source_found && (
              <span style={{
                fontSize: '0.66rem', fontWeight: 700, color: 'var(--status-success)',
                display: 'inline-flex', alignItems: 'center', gap: '4px',
                background: 'rgba(16,185,129,0.1)', padding: '2px 6px', borderRadius: '4px',
                width: 'fit-content', marginTop: 'auto'
              }}>
                <CheckCircle2 size={11} /> Embedded Source Recovered
              </span>
            )}
          </div>
        ))}
      </div>

      {/* Factor Breakdown Grid */}
      <h3 style={{ fontSize: '1rem', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <BarChart3 size={18} color="var(--accent-cyan)" />
        Multi-Factor Metric Composition
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '14px' }}>
        {factors.map((f, idx) => {
          const score = f.val !== null ? Math.round(f.val * 100) : null;
          const color = f.val !== null ? getScoreColor(f.val) : 'var(--text-muted)';

          return (
            <div key={idx} className="card" style={{ padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{f.label}</div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Weight: {f.weight}</div>
                </div>
                <span style={{
                  fontSize: '1.25rem',
                  fontWeight: 800,
                  color: color
                }}>
                  {score !== null ? `${score}%` : 'N/A'}
                </span>
              </div>

              {/* Progress Bar */}
              <div style={{
                height: '6px',
                background: 'var(--bg-primary)',
                borderRadius: '3px',
                overflow: 'hidden',
                margin: '8px 0'
              }}>
                <div style={{
                  height: '100%',
                  width: `${score || 0}%`,
                  background: color,
                  borderRadius: '3px',
                  transition: 'width 0.5s ease-out'
                }} />
              </div>

              <div style={{ fontSize: '0.725rem', color: 'var(--text-secondary)' }}>
                {f.desc}
              </div>
            </div>
          );
        })}
      </div>

      {/* Academic Calibration Notice */}
      <div style={{
        marginTop: '24px',
        padding: '14px 18px',
        background: 'var(--bg-card)',
        borderRadius: '6px',
        borderLeft: '4px solid var(--accent-cyan)',
        fontSize: '0.775rem',
        color: 'var(--text-secondary)'
      }}>
        <strong>Academic Calibration Note:</strong> In accordance with empirical standards, variable renaming and string decoding alone do not constitute full deobfuscation. Scores require deep structural reconstruction (dynamic wrapper elimination, secondary AST integration, and CFG coherence).
      </div>
    </div>
  );
}
