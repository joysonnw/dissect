import React, { useState } from 'react';
import { ChevronRight, ChevronDown, FolderTree, Code2 } from 'lucide-react';

function TreeNode({ node, depth = 0 }) {
  const [expanded, setExpanded] = useState(depth < 3);
  const hasChildren = node.children && node.children.length > 0;

  const getNodeColor = (type) => {
    switch (type) {
      case 'FunctionDef':
      case 'AsyncFunctionDef':
        return '#00f0ff';
      case 'ClassDef':
        return '#3b82f6';
      case 'If':
      case 'While':
      case 'For':
        return '#f59e0b';
      case 'Call':
        return '#10b981';
      case 'Constant':
        return '#a855f7';
      default:
        return 'var(--text-secondary)';
    }
  };

  return (
    <div style={{ marginLeft: `${depth * 14}px`, marginY: '2px' }}>
      <div 
        onClick={() => hasChildren && setExpanded(!expanded)}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: '6px',
          padding: '2px 6px',
          borderRadius: '4px',
          cursor: hasChildren ? 'pointer' : 'default',
          background: expanded ? 'var(--accent-cyan-dim)' : 'transparent',
          border: '1px solid transparent',
          fontSize: '0.775rem',
          fontFamily: 'var(--font-mono)',
          transition: 'all 0.1s ease',
        }}
      >
        {hasChildren ? (
          expanded ? <ChevronDown size={13} color="var(--accent-cyan)" /> : <ChevronRight size={13} color="var(--text-muted)" />
        ) : (
          <span style={{ width: '13px', display: 'inline-block' }} />
        )}
        <span style={{ color: getNodeColor(node.type), fontWeight: 600 }}>{node.type}</span>
        <span style={{ color: 'var(--text-primary)', opacity: 0.9 }}>{node.name !== node.type ? `: ${node.name}` : ''}</span>
        {node.lineno && (
          <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)' }}>L{node.lineno}</span>
        )}
      </div>

      {expanded && hasChildren && (
        <div style={{ borderLeft: '1px solid var(--border-color)', marginLeft: '6px' }}>
          {node.children.map((child, idx) => (
            <TreeNode key={idx} node={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function ASTVisualizer({ astData }) {
  if (!astData || !astData.success) {
    return (
      <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)' }}>
        <p>No valid Abstract Syntax Tree available.</p>
      </div>
    );
  }

  const counts = astData.structural_counts || {};

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Header Metric Bar */}
      <div style={{
        display: 'flex',
        gap: '16px',
        padding: '12px 16px',
        background: 'var(--bg-primary)',
        borderBottom: '1px solid var(--border-color)',
        fontSize: '0.775rem',
        flexWrap: 'wrap'
      }}>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Total Nodes:</strong> {astData.total_nodes}</div>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Max Depth:</strong> {astData.max_tree_depth}</div>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Cyclomatic:</strong> {astData.cyclomatic_complexity}</div>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Functions:</strong> {counts.functions || 0}</div>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Conditionals:</strong> {counts.conditionals || 0}</div>
        <div><strong style={{ color: 'var(--accent-cyan)' }}>Loops:</strong> {counts.loops || 0}</div>
      </div>

      {/* Interactive Tree View */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '16px', background: 'var(--bg-secondary)' }}>
        {astData.tree_visualization_data ? (
          <TreeNode node={astData.tree_visualization_data} depth={0} />
        ) : (
          <p style={{ color: 'var(--text-muted)' }}>Serialized tree structure unavailable.</p>
        )}
      </div>
    </div>
  );
}
