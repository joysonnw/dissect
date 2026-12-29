import React from 'react';
import { Cpu, HardDrive, Globe, Terminal, Lock, HelpCircle, Activity } from 'lucide-react';

export default function SemanticBehaviorView({ behaviorData, explanationData }) {
  if (!behaviorData && !explanationData) {
    return (
      <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)' }}>
        <p>No semantic reconstruction data available.</p>
      </div>
    );
  }

  const {
    program_summary = 'Algorithmic logic.',
    file_operations = [],
    network_operations = [],
    process_operations = [],
    encoding_operations = [],
    security_relevant_operations = [],
    neutral_behavior_categories = []
  } = behaviorData || {};

  const expl = explanationData || {};

  const getCatIcon = (name) => {
    if (name.includes('file')) return <HardDrive size={16} color="#3b82f6" />;
    if (name.includes('network')) return <Globe size={16} color="#00f0ff" />;
    if (name.includes('process')) return <Terminal size={16} color="#f59e0b" />;
    if (name.includes('cryptographic') || name.includes('encoding')) return <Lock size={16} color="#a855f7" />;
    return <Activity size={16} color="#10b981" />;
  };

  return (
    <div style={{ padding: '24px', overflowY: 'auto', height: '100%' }}>
      {/* Program Summary Card */}
      <div className="card" style={{ marginBottom: '20px', borderLeft: '4px solid var(--accent-cyan)' }}>
        <h3 style={{ fontSize: '1rem', marginBottom: '8px', color: 'var(--text-primary)' }}>Reconstructed Program Summary</h3>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{program_summary}</p>
        
        {neutral_behavior_categories.length > 0 && (
          <div style={{ display: 'flex', gap: '8px', marginTop: '12px', flexWrap: 'wrap' }}>
            {neutral_behavior_categories.map((cat, idx) => (
              <span key={idx} className="badge badge-cyan" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                {getCatIcon(cat)}
                {cat}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* 7-Pillar Forensic Explainability Table */}
      <h3 style={{ fontSize: '1rem', marginBottom: '14px', color: 'var(--text-primary)' }}>
        Explainable Forensic Reconstruction Rationale
      </h3>
      <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: '24px' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
          <tbody>
            <tr style={{ borderBottom: '1px solid var(--border-color)', background: 'var(--bg-primary)' }}>
              <td style={{ padding: '12px 16px', fontWeight: 600, width: '220px', color: 'var(--accent-cyan)' }}>1. What was input?</td>
              <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{expl.what_was_input || 'N/A'}</td>
            </tr>
            <tr style={{ borderBottom: '1px solid var(--border-color)' }}>
              <td style={{ padding: '12px 16px', fontWeight: 600, color: 'var(--accent-cyan)' }}>2. What was detected?</td>
              <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{expl.what_was_detected || 'N/A'}</td>
            </tr>
            <tr style={{ borderBottom: '1px solid var(--border-color)', background: 'var(--bg-primary)' }}>
              <td style={{ padding: '12px 16px', fontWeight: 600, color: 'var(--accent-cyan)' }}>3. What the model changed?</td>
              <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{expl.what_the_model_changed || 'N/A'}</td>
            </tr>
            <tr style={{ borderBottom: '1px solid var(--border-color)' }}>
              <td style={{ padding: '12px 16px', fontWeight: 600, color: 'var(--accent-cyan)' }}>4. Why the model changed it?</td>
              <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{expl.why_the_model_changed_it || 'N/A'}</td>
            </tr>
            <tr style={{ borderBottom: '1px solid var(--border-color)', background: 'var(--bg-primary)' }}>
              <td style={{ padding: '12px 16px', fontWeight: 600, color: 'var(--accent-cyan)' }}>5. Is output structurally valid?</td>
              <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{expl.is_output_structurally_valid || 'N/A'}</td>
            </tr>
            <tr style={{ borderBottom: '1px solid var(--border-color)' }}>
              <td style={{ padding: '12px 16px', fontWeight: 600, color: 'var(--accent-cyan)' }}>6. How confident is the system?</td>
              <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{expl.how_confident_the_system_is || 'N/A'}</td>
            </tr>
            <tr style={{ background: 'var(--bg-primary)' }}>
              <td style={{ padding: '12px 16px', fontWeight: 600, color: 'var(--accent-cyan)' }}>7. Behavior preservation?</td>
              <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{expl.behavior_preservation_summary || 'N/A'}</td>
            </tr>
          </tbody>
        </table>
      </div>

      {/* Operational Categories Breakdown */}
      <h3 style={{ fontSize: '1rem', marginBottom: '14px', color: 'var(--text-primary)' }}>
        Identified Operational Calls & APIs
      </h3>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '14px' }}>
        <OperationCard title="File Operations" icon={<HardDrive size={16} color="#3b82f6" />} items={file_operations} />
        <OperationCard title="Network Communications" icon={<Globe size={16} color="#00f0ff" />} items={network_operations} />
        <OperationCard title="Process Execution" icon={<Terminal size={16} color="#f59e0b" />} items={process_operations} />
        <OperationCard title="Encoding & Crypto" icon={<Lock size={16} color="#a855f7" />} items={encoding_operations} />
        <OperationCard title="Runtime Introspection / Hooks" icon={<Activity size={16} color="#ef4444" />} items={security_relevant_operations} />
      </div>
    </div>
  );
}

function OperationCard({ title, icon, items = [] }) {
  return (
    <div className="card" style={{ padding: '16px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
        {icon}
        <span style={{ fontWeight: 600, fontSize: '0.85rem' }}>{title}</span>
        <span className="badge badge-outline" style={{ marginLeft: 'auto', fontSize: '0.65rem' }}>{items.length}</span>
      </div>

      {items.length > 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {items.map((item, idx) => (
            <div key={idx} style={{
              background: 'var(--bg-primary)',
              padding: '6px 10px',
              borderRadius: '4px',
              fontSize: '0.75rem',
              fontFamily: 'var(--font-mono)',
              display: 'flex',
              justifyContent: 'space-between',
              border: '1px solid var(--border-color)'
            }}>
              <span>{item.call}</span>
              {item.lineno && <span style={{ color: 'var(--text-muted)' }}>L{item.lineno}</span>}
            </div>
          ))}
        </div>
      ) : (
        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>No operations identified.</div>
      )}
    </div>
  );
}
