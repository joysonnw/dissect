import React, { useState } from 'react';
import {
  X, Layers, GitFork, Binary, Activity,
  AlertTriangle, Columns, Clock, ShieldCheck, Cpu
} from 'lucide-react';
import ASTVisualizer from './ASTVisualizer';
import CFGVisualizer from './CFGVisualizer';
import IOCView from './IOCView';
import DiffViewer from './DiffViewer';
import PipelineTracker from './PipelineTracker';

export default function AdvancedAnalysisModal({ isOpen, onClose, analysisResult }) {
  const [activeTab, setActiveTab] = useState('diff'); // 'diff' | 'cfg' | 'ast' | 'pipeline' | 'payloads' | 'metrics' | 'ioc' | 'tiers'

  if (!isOpen || !analysisResult) return null;

  const {
    ast_info,
    cfg_info,
    lexical_info = {},
    obfuscation_info = {},
    tier_reports = {},
    ioc_info,
    confidence_info = {},
    story_info = {},
    input_code = '',
    reconstruction_info = {},
    reference_code = '',
  } = analysisResult;

  const payloads = tier_reports?.tier1_encoding_recovery?.extracted_payloads || [];
  const fourTier = story_info?.confidence_verdict?.four_tier_breakdown || {};

  const pipelineSteps = [
    { step_id: 1, name: 'Input Validation', status: 'completed', detail: 'Checked syntax and AST validity' },
    { step_id: 2, name: 'Lexical Parsing', status: 'completed', detail: 'Tokenization and entropy calculation' },
    { step_id: 3, name: 'AST Extraction', status: 'completed', detail: 'Parsed syntax tree and node hierarchy' },
    { step_id: 4, name: 'CFG Extraction', status: 'completed', detail: 'Built basic blocks and control edges' },
    { step_id: 5, name: 'Obfuscation Detection', status: 'completed', detail: 'Pattern heuristics and entropy score' },
    { step_id: 6, name: 'Feature Extraction', status: 'completed', detail: 'Structural graph features extracted' },
    { step_id: 7, name: 'Expression Reduction', status: 'completed', detail: 'Static abstract evaluation of deterministic math & XOR' },
    { step_id: 8, name: 'Structural Unwrapping', status: 'completed', detail: 'Unwrapped exec, lambda, and dead branches' },
    { step_id: 9, name: 'Semantic Reconstruction', status: 'completed', detail: 'Constructed human-readable statements & narrative' },
    { step_id: 10, name: 'Confidence Calibration', status: 'completed', detail: 'Assessed 4-tier verification constraints' },
    { step_id: 11, name: 'Report Generation', status: 'completed', detail: 'Compiled final artifacts and narrative proof' },
  ];

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      zIndex: 1000,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: 'rgba(0, 0, 0, 0.82)',
      backdropFilter: 'blur(8px)',
      padding: '24px',
    }}>
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '14px',
        width: '100%',
        maxWidth: '1180px',
        height: '88vh',
        boxShadow: '0 25px 60px rgba(0, 0, 0, 0.6), 0 0 40px rgba(168, 85, 247, 0.15)',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        animation: 'scaleIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
      }}>
        {/* Header */}
        <div style={{
          padding: '14px 20px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--bg-secondary)',
          flexShrink: 0,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '32px', height: '32px', borderRadius: '8px',
              background: 'rgba(168, 85, 247, 0.15)', border: '1px solid rgba(168, 85, 247, 0.3)',
              display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#c084fc'
            }}>
              <Cpu size={18} />
            </div>
            <div>
              <h3 style={{ fontSize: '1.05rem', fontWeight: 800, margin: 0 }}>
                Advanced Technical & Research Details
              </h3>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                Compiler Internals · Control Flow · Abstract Syntax · Diff · Pipeline Stages
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{
              fontSize: '0.7rem', padding: '3px 8px', borderRadius: '4px',
              background: 'rgba(168, 85, 247, 0.1)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)'
            }}>
              ADVANCED VIEW
            </span>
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
        </div>

        {/* Tab Navigation */}
        <div style={{
          display: 'flex',
          gap: '4px',
          padding: '0 16px',
          background: 'var(--bg-card)',
          borderBottom: '1px solid var(--border-color)',
          height: '42px',
          alignItems: 'center',
          flexShrink: 0,
          overflowX: 'auto',
        }}>
          {[
            { id: 'diff',     label: 'Code Diff',            icon: Columns },
            { id: 'cfg',      label: 'Control Flow (CFG)',   icon: Layers },
            { id: 'ast',      label: 'AST Hierarchy',        icon: GitFork },
            { id: 'pipeline', label: '11 Pipeline Stages',   icon: Clock },
            { id: 'payloads', label: 'Payload Layers',       icon: Binary },
            { id: 'metrics',  label: 'Compiler Metrics',     icon: Activity },
            { id: 'ioc',      label: 'Security Indicators',  icon: AlertTriangle },
            { id: 'tiers',    label: 'Confidence Tiers',     icon: ShieldCheck },
          ].map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`nav-item ${activeTab === id ? 'active' : ''}`}
              style={{ padding: '6px 12px', fontSize: '0.78rem', whiteSpace: 'nowrap' }}
            >
              <Icon size={13} />
              {label}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          {activeTab === 'diff' && (
            <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
              <DiffViewer
                obfuscatedCode={input_code || ''}
                reconstructedCode={reconstruction_info?.reconstructed_code || ''}
                referenceCode={reference_code || ''}
                hasReference={Boolean(reference_code)}
              />
            </div>
          )}

          {activeTab === 'cfg' && (
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <CFGVisualizer cfgData={cfg_info || null} />
            </div>
          )}

          {activeTab === 'ast' && (
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <ASTVisualizer astData={ast_info || null} />
            </div>
          )}

          {activeTab === 'pipeline' && (
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <PipelineTracker steps={pipelineSteps} currentStep={11} isRunning={false} />
            </div>
          )}

          {activeTab === 'payloads' && (
            <div style={{ flex: 1, overflowY: 'auto', padding: '24px' }}>
              <h4 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '14px' }}>
                Extracted Payload Graph & Layer Hierarchy
              </h4>
              {payloads.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {payloads.map((p, idx) => (
                    <div key={idx} style={{
                      background: 'var(--bg-secondary)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px',
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                        <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, fontSize: '0.88rem', color: 'var(--accent-cyan)' }}>
                          {p.payload_id}
                        </span>
                        <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                          Layer Depth: {p.layer_depth} · Encoding: {p.encoding_type}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                        Original Expression: <code style={{ color: 'var(--text-muted)' }}>{p.original_snippet}</code>
                      </div>
                      <div style={{
                        background: 'var(--bg-primary)',
                        padding: '10px',
                        borderRadius: '6px',
                        fontFamily: 'var(--font-mono)',
                        fontSize: '0.78rem',
                        color: 'var(--text-primary)',
                        whiteSpace: 'pre-wrap',
                      }}>
                        {p.decoded_preview}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                  No nested dynamic payloads were detected in this sample.
                </p>
              )}
            </div>
          )}

          {activeTab === 'metrics' && (
            <div style={{ flex: 1, overflowY: 'auto', padding: '24px' }}>
              <h4 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '16px' }}>
                Compiler Internal Metrics
              </h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '14px' }}>
                {[
                  { label: 'Total Lines of Code', value: lexical_info.total_lines || 0 },
                  { label: 'Token Count', value: lexical_info.total_tokens || 0 },
                  { label: 'Shannon Entropy', value: lexical_info.shannon_entropy ? lexical_info.shannon_entropy.toFixed(3) : '0.000' },
                  { label: 'AST Nodes', value: ast_info?.total_nodes || 0 },
                  { label: 'Max Tree Depth', value: ast_info?.max_tree_depth || 0 },
                  { label: 'Cyclomatic Complexity', value: ast_info?.cyclomatic_complexity || 1 },
                  { label: 'CFG Basic Blocks', value: cfg_info?.metrics?.node_count || 0 },
                  { label: 'CFG Edges', value: cfg_info?.metrics?.edge_count || 0 },
                  { label: 'Obfuscation Score', value: `${((obfuscation_info.overall_obfuscation_score || 0) * 100).toFixed(1)}%` },
                ].map(({ label, value }) => (
                  <div key={label} style={{
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '8px',
                    padding: '14px',
                  }}>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '4px' }}>{label}</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)' }}>{value}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'ioc' && (
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <IOCView iocData={ioc_info} />
            </div>
          )}

          {activeTab === 'tiers' && (
            <div style={{ flex: 1, overflowY: 'auto', padding: '24px' }}>
              <h4 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '16px' }}>
                4-Tier Confidence & Verification Calibration
              </h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '14px' }}>
                {Object.entries(fourTier).map(([k, t]) => (
                  <div key={k} style={{
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '8px',
                    padding: '16px',
                  }}>
                    <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '6px' }}>
                      {t.label}
                    </div>
                    <div style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--status-success)', marginBottom: '6px' }}>
                      {t.status}
                    </div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                      {t.detail}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

