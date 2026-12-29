import React, { useState, useEffect, useRef } from 'react';
import {
  FolderPlus, FolderMinus, Play, Square, Shield, Eye, AlertTriangle,
  CheckCircle2, RefreshCw, Radio, HardDrive, Terminal, FileCode,
  ArrowRight, ShieldCheck, ShieldAlert, Lock, Trash2, Activity,
  Sliders, Search
} from 'lucide-react';
import {
  getScanConfig, addScanRoot, removeScanRoot, addCustomExclusion,
  removeCustomExclusion, startScan, cancelScan, getDiscoveredFiles,
  startMonitor, stopMonitor, createEventSource, analyzeDiscoveredPath
} from '../services/api';

export default function MonitorPage({ onAnalyzeFile, onOpenAnalysis }) {
  const [config, setConfig] = useState(null);
  const [discoveredFiles, setDiscoveredFiles] = useState([]);
  const [liveEvents, setLiveEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [monitoring, setMonitoring] = useState(false);
  const [error, setError] = useState(null);
  const [newRootInput, setNewRootInput] = useState('');
  const [confirmModal, setConfirmModal] = useState(null);
  const [newExclusionInput, setNewExclusionInput] = useState('');
  const [filterTerm, setFilterTerm] = useState('');

  const eventSourceRef = useRef(null);
  const eventsEndRef = useRef(null);

  const loadData = async () => {
    try {
      const cfg = await getScanConfig();
      setConfig(cfg);
      setMonitoring(cfg.monitor?.active || false);
      setScanning(cfg.scan_running || false);

      const files = await getDiscoveredFiles(100);
      setDiscoveredFiles(files || []);
      setError(null);
    } catch (err) {
      setError(err.message || 'Failed to load scan scope configuration');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();

    // Setup SSE Live Telemetry
    try {
      const es = createEventSource();
      eventSourceRef.current = es;

      es.onmessage = (e) => {
        try {
          const evt = JSON.parse(e.data);
          setLiveEvents(prev => [evt, ...prev.slice(0, 49)]);

          if (evt.event_type === 'scan_started') setScanning(true);
          if (evt.event_type === 'scan_completed' || evt.event_type === 'scan_failed' || evt.event_type === 'scan_cancelled') {
            setScanning(false);
            getDiscoveredFiles(100).then(f => setDiscoveredFiles(f || []));
          }
          if (evt.event_type === 'monitoring_started') setMonitoring(true);
          if (evt.event_type === 'monitoring_stopped') setMonitoring(false);
          if (evt.event_type === 'investigation_completed' || evt.event_type === 'candidate_inspected') {
            getDiscoveredFiles(100).then(f => setDiscoveredFiles(f || []));
          }
        } catch {
          // ignore heartbeat / malformed data
        }
      };

      es.onerror = () => {
        // SSE disconnected or reconnecting
      };
    } catch {
      // EventSource setup failed
    }

    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);

  const handleAddRootSubmit = () => {
    const trimmed = newRootInput.trim();
    if (!trimmed) return;
    setConfirmModal({
      path: trimmed,
      title: 'Confirm Approved Scan Scope',
      message: `Are you sure you want to approve scanning and monitoring for: \n"${trimmed}"?\n\nDISSECT will perform metadata discovery and static inspection within this folder only. Discovered code will NEVER be executed.`
    });
  };

  const confirmAddRoot = async () => {
    if (!confirmModal?.path) return;
    const path = confirmModal.path;
    setConfirmModal(null);
    setLoading(true);
    try {
      await addScanRoot(path);
      setNewRootInput('');
      await loadData();
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  };

  const handleRemoveRoot = async (rootPath) => {
    setLoading(true);
    try {
      await removeScanRoot(rootPath);
      await loadData();
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  };

  const handleToggleMonitor = async () => {
    setError(null);
    try {
      if (monitoring) {
        await stopMonitor();
        setMonitoring(false);
      } else {
        await startMonitor();
        setMonitoring(true);
      }
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleStartScan = async () => {
    setError(null);
    try {
      await startScan(true);
      setScanning(true);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCancelScan = async () => {
    try {
      await cancelScan();
      setScanning(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddExclusion = async () => {
    const trimmed = newExclusionInput.trim();
    if (!trimmed) return;
    try {
      await addCustomExclusion(trimmed);
      setNewExclusionInput('');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRemoveExclusion = async (pat) => {
    try {
      await removeCustomExclusion(pat);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAnalyzeCandidate = async (canonicalPath) => {
    try {
      setLoading(true);
      const res = await analyzeDiscoveredPath(canonicalPath);
      if (res?.analysis_id) {
        onOpenAnalysis(res.analysis_id);
      }
    } catch (err) {
      setError(err.message || 'Analysis on candidate file failed');
    } finally {
      setLoading(false);
    }
  };

  const approvedRoots = config?.status?.approved_roots || [];
  const customExclusions = config?.status?.custom_exclusions || [];
  const systemExclusionsCount = config?.status?.system_exclusions_count || 0;
  const llmEnabled = config?.status?.llm_external_enabled;

  const filteredDiscovered = discoveredFiles.filter(f => {
    if (!filterTerm.trim()) return true;
    const term = filterTerm.toLowerCase();
    return (
      (f.filename || '').toLowerCase().includes(term) ||
      (f.canonical_path || '').toLowerCase().includes(term) ||
      (f.file_format || '').toLowerCase().includes(term)
    );
  });

  return (
    <div style={{ height: '100%', overflowY: 'auto', padding: '36px 40px' }}>
      <div style={{ maxWidth: '1080px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
        
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <Radio size={20} color="var(--accent-cyan)" />
              <h1 style={{ fontSize: '1.75rem', fontWeight: 900, letterSpacing: '-0.03em', margin: 0 }}>
                Discovery & Real-Time Monitor
              </h1>
            </div>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', margin: 0 }}>
              Privacy-First file discovery & continuous static inspection. Scope is strictly confined to user-approved boundaries.
            </p>
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={handleToggleMonitor}
              className={monitoring ? "btn btn-secondary" : "btn btn-primary"}
              style={{ padding: '8px 16px', fontSize: '0.84rem', gap: '8px' }}
            >
              {monitoring ? <Square size={14} color="var(--status-error)" /> : <Play size={14} />}
              {monitoring ? "Stop Monitor" : "Start Monitor"}
            </button>

            <button
              onClick={scanning ? handleCancelScan : handleStartScan}
              disabled={approvedRoots.length === 0}
              className="btn btn-secondary"
              style={{ padding: '8px 16px', fontSize: '0.84rem', gap: '8px' }}
            >
              <RefreshCw size={14} style={{ animation: scanning ? 'spin 1.2s linear infinite' : 'none' }} />
              {scanning ? "Cancel Scan" : "Run Discovery Scan"}
            </button>
          </div>
        </div>

        {/* Error Alert */}
        {error && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.12)', border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: '10px', padding: '12px 16px', display: 'flex', alignItems: 'center', gap: '10px',
            color: 'var(--status-error)', fontSize: '0.88rem'
          }}>
            <AlertTriangle size={16} />
            <span style={{ flex: 1 }}>{error}</span>
            <button onClick={() => setError(null)} style={{ background: 'transparent', border: 'none', color: 'inherit', cursor: 'pointer' }}>✕</button>
          </div>
        )}

        {/* Metrics Bar */}
        <div style={{
          display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px'
        }}>
          {/* Approved Roots */}
          <div style={{
            background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '10px',
            padding: '16px', display: 'flex', flexDirection: 'column', gap: '6px'
          }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
              Approved Roots
            </div>
            <div style={{ fontSize: '1.6rem', fontWeight: 900, fontFamily: 'var(--font-mono)' }}>
              {approvedRoots.length}
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
              Explicit scope boundary
            </div>
          </div>

          {/* Monitoring State */}
          <div style={{
            background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '10px',
            padding: '16px', display: 'flex', flexDirection: 'column', gap: '6px'
          }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
              Watchdog Monitor
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <div style={{
                width: '10px', height: '10px', borderRadius: '50%',
                background: monitoring ? 'var(--status-success)' : 'var(--text-muted)',
                boxShadow: monitoring ? '0 0 10px var(--status-success)' : 'none'
              }} />
              <div style={{ fontSize: '1.25rem', fontWeight: 900 }}>
                {monitoring ? "Active" : "Idle"}
              </div>
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
              {monitoring ? "Streaming filesystem events" : "Paused"}
            </div>
          </div>

          {/* Discovered Candidates */}
          <div style={{
            background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '10px',
            padding: '16px', display: 'flex', flexDirection: 'column', gap: '6px'
          }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
              Discovered Inventory
            </div>
            <div style={{ fontSize: '1.6rem', fontWeight: 900, fontFamily: 'var(--font-mono)' }}>
              {discoveredFiles.length}
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
              Persisted in SQLite database
            </div>
          </div>

          {/* Privacy Guarantee */}
          <div style={{
            background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '10px',
            padding: '16px', display: 'flex', flexDirection: 'column', gap: '6px'
          }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
              Execution Policy
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--status-success)', fontWeight: 800, fontSize: '0.95rem' }}>
              <Lock size={15} />
              <span>Zero-Execution</span>
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
              {llmEnabled ? "External LLM authorized" : "Local-only deterministic mode"}
            </div>
          </div>
        </div>

        {/* Scope Configuration Card */}
        <div style={{
          background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '12px',
          padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ShieldCheck size={18} color="var(--accent-cyan)" />
              <h3 style={{ fontSize: '1rem', fontWeight: 800, margin: 0 }}>Approved Scan Scope</h3>
            </div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
              {systemExclusionsCount} OS Sensitive Exclusions Enforced
            </span>
          </div>

          {/* Add Root Form */}
          <div style={{ display: 'flex', gap: '10px' }}>
            <input
              type="text"
              placeholder="Enter directory path (e.g. C:\MyProjects\Repo or /home/user/code)..."
              value={newRootInput}
              onChange={e => setNewRootInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleAddRootSubmit()}
              style={{
                flex: 1, padding: '9px 14px', borderRadius: '8px', border: '1px solid var(--border-color)',
                background: 'var(--bg-secondary)', color: 'var(--text-primary)', fontSize: '0.85rem',
                fontFamily: 'var(--font-mono)'
              }}
            />
            <button
              onClick={handleAddRootSubmit}
              className="btn btn-primary"
              style={{ padding: '9px 18px', fontSize: '0.84rem', gap: '6px' }}
            >
              <FolderPlus size={15} />
              Approve Root
            </button>
          </div>

          {/* List of Approved Roots */}
          {approvedRoots.length === 0 ? (
            <div style={{
              padding: '24px', textAlign: 'center', borderRadius: '8px',
              border: '1px dashed var(--border-color)', color: 'var(--text-muted)', fontSize: '0.85rem'
            }}>
              No scan roots approved yet. DISSECT will not inspect any file until you explicitly approve a directory above.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {approvedRoots.map(root => (
                <div key={root} style={{
                  display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                  padding: '10px 14px', borderRadius: '8px', background: 'var(--bg-secondary)',
                  border: '1px solid var(--border-color)', fontFamily: 'var(--font-mono)', fontSize: '0.82rem'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <HardDrive size={15} color="var(--accent-cyan)" />
                    <span>{root}</span>
                  </div>
                  <button
                    onClick={() => handleRemoveRoot(root)}
                    className="btn btn-secondary"
                    style={{ padding: '5px 10px', fontSize: '0.74rem', color: 'var(--status-error)' }}
                    title="Remove from approved scope"
                  >
                    <FolderMinus size={13} />
                    Revoke
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Custom Exclusions */}
          <div style={{ paddingTop: '8px', borderTop: '1px solid var(--border-color)' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Custom Exclusions (Folder or Pattern)
            </div>
            <div style={{ display: 'flex', gap: '8px', marginBottom: '10px' }}>
              <input
                type="text"
                placeholder="Exclusion pattern (e.g. secret_test, .myenv, test_data)..."
                value={newExclusionInput}
                onChange={e => setNewExclusionInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleAddExclusion()}
                style={{
                  flex: 1, padding: '7px 12px', borderRadius: '6px', border: '1px solid var(--border-color)',
                  background: 'var(--bg-secondary)', color: 'var(--text-primary)', fontSize: '0.8rem'
                }}
              />
              <button
                onClick={handleAddExclusion}
                className="btn btn-secondary"
                style={{ padding: '7px 14px', fontSize: '0.8rem' }}
              >
                Add Exclusion
              </button>
            </div>

            {customExclusions.length > 0 && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                {customExclusions.map(pat => (
                  <span key={pat} style={{
                    display: 'flex', alignItems: 'center', gap: '6px', padding: '4px 8px',
                    borderRadius: '4px', background: 'var(--bg-secondary)', border: '1px solid var(--border-color)',
                    fontSize: '0.75rem', fontFamily: 'var(--font-mono)'
                  }}>
                    {pat}
                    <button
                      onClick={() => handleRemoveExclusion(pat)}
                      style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', padding: 0 }}
                    >
                      ✕
                    </button>
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Live SSE Telemetry Feed */}
        <div style={{
          background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '12px',
          padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Activity size={17} color="var(--accent-cyan)" />
              <h3 style={{ fontSize: '1rem', fontWeight: 800, margin: 0 }}>Real-Time Event Feed</h3>
            </div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
              {liveEvents.length} Recent Events Broadcasted
            </span>
          </div>

          <div style={{
            maxHeight: '180px', overflowY: 'auto', background: 'var(--bg-secondary)',
            borderRadius: '8px', padding: '10px 14px', display: 'flex', flexDirection: 'column',
            gap: '6px', fontFamily: 'var(--font-mono)', fontSize: '0.78rem'
          }}>
            {liveEvents.length === 0 ? (
              <div style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '12px 0' }}>
                Awaiting filesystem activity or scan start...
              </div>
            ) : (
              liveEvents.map((evt, idx) => (
                <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.72rem' }}>
                    {new Date((evt.timestamp || Date.now() / 1000) * 1000).toLocaleTimeString()}
                  </span>
                  <span style={{
                    padding: '2px 6px', borderRadius: '4px', fontSize: '0.7rem', fontWeight: 700,
                    background: evt.event_type.includes('fail') ? 'rgba(239, 68, 68, 0.2)' :
                                evt.event_type.includes('completed') ? 'rgba(16, 185, 129, 0.2)' : 'rgba(0, 240, 255, 0.15)',
                    color: evt.event_type.includes('fail') ? 'var(--status-error)' :
                           evt.event_type.includes('completed') ? 'var(--status-success)' : 'var(--accent-cyan)'
                  }}>
                    {evt.event_type}
                  </span>
                  <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {evt.path || evt.filename || evt.message || JSON.stringify(evt.roots || '')}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Discovered Files Table */}
        <div style={{
          background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '12px',
          padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <FileCode size={18} color="var(--accent-cyan)" />
              <h3 style={{ fontSize: '1rem', fontWeight: 800, margin: 0 }}>
                Discovered Files ({filteredDiscovered.length})
              </h3>
            </div>

            <div style={{ position: 'relative', width: '260px' }}>
              <Search size={14} color="var(--text-muted)" style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type="text"
                placeholder="Filter files..."
                value={filterTerm}
                onChange={e => setFilterTerm(e.target.value)}
                style={{
                  width: '100%', padding: '6px 10px 6px 30px', borderRadius: '6px',
                  border: '1px solid var(--border-color)', background: 'var(--bg-secondary)',
                  color: 'var(--text-primary)', fontSize: '0.78rem'
                }}
              />
            </div>
          </div>

          {filteredDiscovered.length === 0 ? (
            <div style={{
              padding: '30px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.85rem'
            }}>
              No files discovered yet. Click "Run Discovery Scan" or drop Python files into an approved folder while the monitor is running.
            </div>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem', fontFamily: 'var(--font-mono)' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid var(--border-color)', color: 'var(--text-muted)', textAlign: 'left' }}>
                    <th style={{ padding: '8px 10px' }}>File</th>
                    <th style={{ padding: '8px 10px' }}>Format</th>
                    <th style={{ padding: '8px 10px' }}>Size</th>
                    <th style={{ padding: '8px 10px' }}>SHA-256</th>
                    <th style={{ padding: '8px 10px' }}>Triage Status</th>
                    <th style={{ padding: '8px 10px', textAlign: 'right' }}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredDiscovered.map((item, idx) => (
                    <tr key={idx} style={{ borderBottom: '1px solid var(--border-color)' }}>
                      <td style={{ padding: '10px', fontWeight: 700, color: 'var(--text-primary)' }}>
                        <div style={{ display: 'flex', flexDirection: 'column' }}>
                          <span>{item.filename}</span>
                          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontWeight: 400 }}>
                            {item.canonical_path}
                          </span>
                        </div>
                      </td>
                      <td style={{ padding: '10px' }}>
                        <span style={{
                          padding: '2px 6px', borderRadius: '4px', fontSize: '0.72rem',
                          background: item.file_format === 'python_source' ? 'rgba(0, 240, 255, 0.1)' : 'var(--bg-secondary)',
                          color: item.file_format === 'python_source' ? 'var(--accent-cyan)' : 'var(--text-secondary)'
                        }}>
                          {item.file_format || 'unknown'}
                        </span>
                      </td>
                      <td style={{ padding: '10px', color: 'var(--text-muted)' }}>
                        {(item.file_size / 1024).toFixed(1)} KB
                      </td>
                      <td style={{ padding: '10px', color: 'var(--text-muted)', fontSize: '0.72rem' }}>
                        {item.sha256 ? `${item.sha256.substring(0, 10)}...` : 'pending'}
                      </td>
                      <td style={{ padding: '10px' }}>
                        <span style={{
                          padding: '2px 6px', borderRadius: '4px', fontSize: '0.72rem',
                          color: item.triage_status === 'completed' || item.triage_status === 'analyzed' ? 'var(--status-success)' :
                                 item.triage_status === 'rejected' ? 'var(--status-error)' : 'var(--status-warning)'
                        }}>
                          {item.triage_status}
                        </span>
                      </td>
                      <td style={{ padding: '10px', textAlign: 'right' }}>
                        {item.analysis_id ? (
                          <button
                            onClick={() => onOpenAnalysis(item.analysis_id)}
                            className="btn btn-secondary"
                            style={{ padding: '4px 10px', fontSize: '0.75rem', gap: '4px' }}
                          >
                            <span>View Report</span>
                            <ArrowRight size={12} />
                          </button>
                        ) : (
                          <button
                            onClick={() => handleAnalyzeCandidate(item.canonical_path)}
                            className="btn btn-primary"
                            style={{ padding: '4px 10px', fontSize: '0.75rem', gap: '4px' }}
                          >
                            <span>Analyze</span>
                            <ArrowRight size={12} />
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

      </div>

      {/* Confirmation Modal */}
      {confirmModal && (
        <div style={{
          position: 'fixed', inset: 0, zIndex: 1000, display: 'flex', alignItems: 'center',
          justifyContent: 'center', background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(5px)', padding: '20px'
        }}>
          <div style={{
            background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '14px',
            width: '100%', maxWidth: '460px', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--accent-cyan)' }}>
              <Shield size={20} />
              <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 800 }}>{confirmModal.title}</h3>
            </div>
            <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.5, whiteSpace: 'pre-wrap' }}>
              {confirmModal.message}
            </p>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '8px' }}>
              <button
                onClick={() => setConfirmModal(null)}
                className="btn btn-secondary"
                style={{ padding: '7px 16px', fontSize: '0.84rem' }}
              >
                Cancel
              </button>
              <button
                onClick={confirmAddRoot}
                className="btn btn-primary"
                style={{ padding: '7px 16px', fontSize: '0.84rem' }}
              >
                Confirm & Approve
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
