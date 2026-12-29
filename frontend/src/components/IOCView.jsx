import React from 'react';
import { Fingerprint, Globe, Shield, HardDrive, Hash, AlertTriangle } from 'lucide-react';

export default function IOCView({ iocData }) {
  if (!iocData || !iocData.indicators || iocData.indicators.length === 0) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
        <Fingerprint size={32} style={{ marginBottom: '12px', opacity: 0.5 }} />
        <p style={{ fontSize: '0.9rem' }}>No static string indicators (URLs, IPs, paths, or hashes) extracted.</p>
      </div>
    );
  }

  const { indicators = [], disclaimer } = iocData;

  const getTypeIcon = (type) => {
    if (type.includes('URL') || type.includes('IP')) return <Globe size={14} color="#00f0ff" />;
    if (type.includes('Path')) return <HardDrive size={14} color="#3b82f6" />;
    if (type.includes('Hash')) return <Hash size={14} color="#a855f7" />;
    return <Fingerprint size={14} color="#f59e0b" />;
  };

  return (
    <div style={{ padding: '24px', overflowY: 'auto', height: '100%' }}>
      {/* Neutral Disclaimer Banner */}
      <div className="card" style={{
        background: 'var(--bg-primary)',
        borderLeft: '4px solid var(--status-warning)',
        marginBottom: '20px',
        padding: '14px 18px',
        display: 'flex',
        alignItems: 'center',
        gap: '12px'
      }}>
        <AlertTriangle size={18} color="var(--status-warning)" style={{ flexShrink: 0 }} />
        <div style={{ fontSize: '0.775rem', color: 'var(--text-secondary)' }}>
          <strong>Neutral Forensic Context:</strong> {disclaimer || 'Extracted indicators provide static string context. Static extraction does not designate an address, path, or key as malicious.'}
        </div>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
        <h3 style={{ fontSize: '1rem', color: 'var(--text-primary)' }}>Extracted Static String Indicators</h3>
        <span className="badge badge-cyan">{indicators.length} Total Found</span>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
          <thead>
            <tr style={{ background: 'var(--bg-primary)', borderBottom: '1px solid var(--border-color)', textAlign: 'left' }}>
              <th style={{ padding: '12px 16px', color: 'var(--text-primary)', fontWeight: 600 }}>Type</th>
              <th style={{ padding: '12px 16px', color: 'var(--text-primary)', fontWeight: 600 }}>Indicator Value</th>
              <th style={{ padding: '12px 16px', color: 'var(--text-primary)', fontWeight: 600 }}>Classification</th>
              <th style={{ padding: '12px 16px', color: 'var(--text-primary)', fontWeight: 600 }}>Context</th>
            </tr>
          </thead>
          <tbody>
            {indicators.map((item, idx) => (
              <tr key={idx} style={{ borderBottom: '1px solid var(--border-color)' }}>
                <td style={{ padding: '12px 16px', display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600 }}>
                  {getTypeIcon(item.indicator_type)}
                  {item.indicator_type}
                </td>
                <td style={{ padding: '12px 16px', fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)' }}>
                  <code>{item.value}</code>
                </td>
                <td style={{ padding: '12px 16px' }}>
                  <span className="badge badge-outline">{item.label}</span>
                </td>
                <td style={{ padding: '12px 16px', color: 'var(--text-muted)' }}>
                  {item.context}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
