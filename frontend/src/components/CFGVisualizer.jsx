import React, { useState } from 'react';
import { GitCommit, ArrowDown, GitFork, RotateCcw, ShieldAlert, CheckCircle2 } from 'lucide-react';

export default function CFGVisualizer({ cfgData }) {
  const [selectedNode, setSelectedNode] = useState(null);

  if (!cfgData || !cfgData.success) {
    return (
      <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)' }}>
        <p>No valid Control Flow Graph available.</p>
      </div>
    );
  }

  const { metrics, nodes = [], edges = [] } = cfgData;

  const getNodeColor = (type) => {
    switch (type) {
      case 'entry': return '#10b981';
      case 'exit': return '#ef4444';
      case 'branch': return '#f59e0b';
      case 'loop': return '#a855f7';
      case 'terminal': return '#dc2626';
      default: return 'var(--accent-cyan)';
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Metrics Header */}
      <div style={{
        display: 'flex',
        gap: '16px',
        padding: '12px 16px',
        background: 'var(--bg-primary)',
        borderBottom: '1px solid var(--border-color)',
        fontSize: '0.775rem',
        alignItems: 'center',
        flexWrap: 'wrap'
      }}>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Basic Blocks:</strong> {metrics.node_count}</div>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Flow Edges:</strong> {metrics.edge_count}</div>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Graph Density:</strong> {metrics.graph_density}</div>
        <div>
          <strong style={{ color: 'var(--accent-cyan)' }}>Cycles (Loops):</strong>{' '}
          <span style={{ color: metrics.has_cycles ? '#f59e0b' : '#10b981' }}>
            {metrics.has_cycles ? 'Detected' : 'None (DAG)'}
          </span>
        </div>
      </div>

      {/* Main Graph & Flow Inspector */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', flex: 1, overflow: 'hidden' }}>
        {/* Flow Blocks Stream */}
        <div style={{ overflowY: 'auto', padding: '20px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {nodes.map((node) => {
            const outEdges = edges.filter(e => e.source === node.id);
            const isSelected = selectedNode?.id === node.id;

            return (
              <div
                key={node.id}
                onClick={() => setSelectedNode(node)}
                style={{
                  background: isSelected ? 'var(--bg-elevated)' : 'var(--bg-card)',
                  border: `1px solid ${isSelected ? getNodeColor(node.type) : 'var(--border-color)'}`,
                  borderRadius: '6px',
                  padding: '12px 16px',
                  cursor: 'pointer',
                  boxShadow: isSelected ? '0 0 15px rgba(0,240,255,0.1)' : 'none',
                  transition: 'all 0.15s ease',
                  maxWidth: '520px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{
                    fontFamily: 'var(--font-mono)',
                    fontSize: '0.75rem',
                    fontWeight: 700,
                    color: getNodeColor(node.type)
                  }}>
                    [{node.id}] {node.type.toUpperCase()}
                  </span>
                  {node.lineno && (
                    <span style={{ fontSize: '0.675rem', color: 'var(--text-muted)' }}>Line {node.lineno}</span>
                  )}
                </div>

                <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--text-primary)' }}>
                  {node.label}
                </div>

                {outEdges.length > 0 && (
                  <div style={{ marginTop: '8px', paddingTop: '8px', borderTop: '1px solid var(--border-color)', display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                    {outEdges.map((e, idx) => (
                      <span key={idx} style={{
                        fontSize: '0.675rem',
                        padding: '2px 6px',
                        borderRadius: '4px',
                        background: e.type === 'branch_true' ? 'rgba(16,185,129,0.15)' : (e.type === 'branch_false' ? 'rgba(239,68,68,0.15)' : 'var(--bg-primary)'),
                        color: e.type === 'branch_true' ? '#10b981' : (e.type === 'branch_false' ? '#ef4444' : 'var(--text-secondary)'),
                        border: '1px solid var(--border-color)',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '3px'
                      }}>
                        <ArrowDown size={10} />
                        {e.label ? `${e.label} -> ` : '-> '}
                        <strong>{e.target}</strong>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Selected Node Details Sidepanel */}
        <div style={{
          background: 'var(--bg-primary)',
          borderLeft: '1px solid var(--border-color)',
          padding: '16px',
          overflowY: 'auto'
        }}>
          <h4 style={{ fontSize: '0.85rem', marginBottom: '12px', color: 'var(--text-primary)' }}>Block Inspector</h4>
          {selectedNode ? (
            <div style={{ fontSize: '0.8rem', display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Block Identifier:</span>
                <div style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{selectedNode.id}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Semantic Type:</span>
                <div>{selectedNode.type}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Source Reference:</span>
                <div>{selectedNode.lineno ? `Line ${selectedNode.lineno}` : 'Synthetic Block'}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>Primary Operation:</span>
                <pre style={{
                  background: 'var(--bg-secondary)',
                  padding: '8px',
                  borderRadius: '4px',
                  marginTop: '4px',
                  fontSize: '0.75rem',
                  border: '1px solid var(--border-color)'
                }}>
                  {selectedNode.label}
                </pre>
              </div>
            </div>
          ) : (
            <p style={{ fontSize: '0.775rem', color: 'var(--text-muted)' }}>Click any basic block node to inspect its statements and outgoing flow branches.</p>
          )}
        </div>
      </div>
    </div>
  );
}

function varColor(type) {
  switch (type) {
    case 'entry': return '#10b981';
    case 'exit': return '#ef4444';
    case 'branch': return '#f59e0b';
    case 'loop': return '#a855f7';
    default: return 'var(--accent-cyan)';
  }
}
