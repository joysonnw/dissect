import React, { useState, useEffect } from 'react';
import {
  ArrowLeft, Cpu, Download, RefreshCw, AlertCircle,
  Copy, Check, Sparkles, BookOpen, Code2, ShieldCheck,
  Code, HelpCircle, Columns, ShieldAlert, ShieldX, CheckCircle2,
  ExternalLink, Globe, FileCode, Terminal, Lock, FileWarning,
  GitBranch, Activity, Layers, AlertTriangle, CheckCircle, Info
} from 'lucide-react';
import AdvancedAnalysisModal from '../components/AdvancedAnalysisModal';
import WhyModal from '../components/WhyModal';
import DiffViewer from '../components/DiffViewer';
import { getAnalysis, getTaskStatus, getReportDownloadUrl, requestLLMExplanation } from '../services/api';

export default function AnalysisWorkspace({ analysisId, taskId, sourceCode, onBack }) {
  const [activeTab, setActiveTab] = useState('summary'); // 'summary' | 'code' | 'evidence'
  const [analysisResult, setAnalysisResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [codeViewMode, setCodeViewMode] = useState('reconstructed'); // 'reconstructed' | 'original' | 'diff'
  const [copiedCode, setCopiedCode] = useState(false);
  const [advancedOpen, setAdvancedOpen] = useState(false);
  const [activeWhyData, setActiveWhyData] = useState(null);
  const [localLlmExplanation, setLocalLlmExplanation] = useState(null);
  const [refreshingLlm, setRefreshingLlm] = useState(false);

  useEffect(() => {
    let isMounted = true;
    let pollInterval = null;

    const fetchResultDirectly = async (aid) => {
      try {
        const data = await getAnalysis(aid);
        if (isMounted) {
          setAnalysisResult(data);
          setLoading(false);
        }
      } catch (err) {
        if (isMounted && !taskId) {
          setError(err.message || 'Failed to load analysis result');
          setLoading(false);
        }
      }
    };

    const pollTask = async (tid) => {
      try {
        const taskData = await getTaskStatus(tid);
        if (!isMounted) return;

        if (taskData.status === 'completed' && taskData.result) {
          setAnalysisResult(taskData.result);
          setLoading(false);
          if (pollInterval) clearInterval(pollInterval);
        } else if (taskData.status === 'failed') {
          setError(taskData.error || 'Analysis could not be completed.');
          setLoading(false);
          if (pollInterval) clearInterval(pollInterval);
        }
      } catch (err) {
        if (analysisId) {
          await fetchResultDirectly(analysisId);
        }
      }
    };

    if (analysisId) {
      fetchResultDirectly(analysisId);
    }

    if (taskId) {
      pollTask(taskId);
      pollInterval = setInterval(() => pollTask(taskId), 1000);
    }

    return () => {
      isMounted = false;
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [analysisId, taskId]);

  const currentAnalysisId = analysisResult?.analysis_id || analysisId;
  const storyInfo = analysisResult?.story_info;
  const whatItDoes = storyInfo?.what_it_does || {};
  const whatWasHidden = storyInfo?.what_was_hidden || {};
  const recoverySteps = storyInfo?.recovery_steps || [];
  const confidenceVerdict = storyInfo?.confidence_verdict || {};
  const threatAssessment = storyInfo?.threat_assessment || {};

  const classification = threatAssessment.classification || 'LIKELY BENIGN';
  const analysisConfidence = threatAssessment.analysis_confidence || 'HIGH';
  const intentSummary = threatAssessment.intent_summary || whatItDoes.summary || 'The program performs deterministic operations.';
  const keyActivities = threatAssessment.key_activities || whatItDoes.numbered_steps || [];
  const whyFlagged = threatAssessment.why_flagged || [];
  const whatWasRecovered = threatAssessment.what_was_recovered || [];
  const indicators = threatAssessment.indicators || {};
  const uncertainties = threatAssessment.uncertainties || confidenceVerdict.what_remains_uncertain || [];

  const obfuscationScore = threatAssessment.obfuscation_score ?? (analysisResult?.obfuscation_info?.score ? Math.round(analysisResult.obfuscation_info.score * 100) : 0);
  const obfuscationConfidence = threatAssessment.obfuscation_confidence || 'HIGH';
  const behaviorConfidence = threatAssessment.behavior_confidence || 'HIGH';
  const maliciousnessVerdict = threatAssessment.maliciousness_verdict || classification;
  const maliciousnessConfidence = threatAssessment.maliciousness_confidence || analysisConfidence;
  const threatSubtype = threatAssessment.threat_subtype || null;
  const potentialImpact = threatAssessment.potential_impact || null;
  const analystRecommendations = threatAssessment.analyst_recommendations || [];
  const executionFlowSummary = threatAssessment.execution_flow_summary || null;
  const dataFlowRelationships = threatAssessment.data_flow_relationships || [];
  const detailedFindings = threatAssessment.detailed_findings || [];
  const unusedImports = threatAssessment.unused_imports || [];
  const policyLimitations = threatAssessment.limitations || [];

  const getSeverityStyle = (sev) => {
    switch (sev) {
      case 'CRITICAL':
        return { color: '#ef4444', bg: 'rgba(239, 68, 68, 0.14)', border: 'rgba(239, 68, 68, 0.35)' };
      case 'HIGH':
        return { color: '#f97316', bg: 'rgba(249, 115, 22, 0.14)', border: 'rgba(249, 115, 22, 0.35)' };
      case 'MEDIUM':
        return { color: '#eab308', bg: 'rgba(234, 179, 8, 0.14)', border: 'rgba(234, 179, 8, 0.35)' };
      case 'LOW':
      default:
        return { color: '#06b6d4', bg: 'rgba(6, 182, 212, 0.14)', border: 'rgba(6, 182, 212, 0.35)' };
    }
  };

  // Threat Badge Colors
  const getThreatBadgeStyle = () => {
    switch (classification) {
      case 'LIKELY MALICIOUS':
        return { color: 'var(--status-error)', bg: 'rgba(239, 68, 68, 0.12)', border: 'rgba(239, 68, 68, 0.3)', icon: ShieldX };
      case 'SUSPICIOUS':
        return { color: 'var(--status-warning)', bg: 'rgba(245, 158, 11, 0.12)', border: 'rgba(245, 158, 11, 0.3)', icon: ShieldAlert };
      case 'INCONCLUSIVE':
        return { color: 'var(--text-muted)', bg: 'rgba(148, 163, 184, 0.12)', border: 'rgba(148, 163, 184, 0.3)', icon: AlertCircle };
      default: // LIKELY BENIGN
        return { color: 'var(--status-success)', bg: 'rgba(16, 185, 129, 0.12)', border: 'rgba(16, 185, 129, 0.3)', icon: CheckCircle2 };
    }
  };

  const threatStyle = getThreatBadgeStyle();
  const ThreatIcon = threatStyle.icon;

  const activeCode = codeViewMode === 'reconstructed'
    ? (analysisResult?.reconstruction_info?.reconstructed_code || '')
    : (analysisResult?.input_code || sourceCode || '');

  const handleCopyCode = () => {
    navigator.clipboard.writeText(activeCode);
    setCopiedCode(true);
    setTimeout(() => setCopiedCode(false), 2000);
  };

  const handleDownloadCode = () => {
    const blob = new Blob([activeCode], { type: 'text/x-python' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = codeViewMode === 'reconstructed' ? 'deobfuscated_output.py' : 'original_input.py';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleOpenWhy = () => {
    setActiveWhyData({
      title: `Threat Triage: ${classification}`,
      short_label: classification,
      description: threatAssessment.threat_rationale || intentSummary,
      why: (whyFlagged.length > 0)
        ? `DISSECT flagged this code because:\n• ${whyFlagged.join('\n• ')}`
        : 'Statically inspected AST calls and confirmed deterministic non-harmful behavior.',
      evidence: whatWasRecovered.join('; '),
      facts: uncertainties,
      confidence: `Analysis Certainty: ${analysisConfidence}`,
    });
  };

  const handleRefreshLlm = async () => {
    if (!currentAnalysisId) return;
    setRefreshingLlm(true);
    try {
      const res = await requestLLMExplanation(currentAnalysisId);
      setLocalLlmExplanation(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setRefreshingLlm(false);
    }
  };

  const activeLlm = localLlmExplanation || analysisResult?.llm_explanation;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      
      {/* ── Top Header Bar ── */}
      <div style={{
        height: '52px',
        borderBottom: '1px solid var(--border-color)',
        background: 'var(--bg-card)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 20px',
        flexShrink: 0,
      }}>
        {/* Left: Back & Filename */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            onClick={onBack}
            className="btn btn-secondary"
            style={{ padding: '5px 12px', fontSize: '0.8rem', gap: '5px' }}
          >
            <ArrowLeft size={13} />
            Analyze
          </button>

          <span style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            {analysisResult?.filename || 'sample.py'}
          </span>
        </div>

        {/* Right: Threat Pill, Advanced Details & PDF */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {analysisResult && (
            <>
              {/* Threat Triage Pill */}
              <span style={{
                fontSize: '0.72rem', fontWeight: 800, padding: '3px 10px', borderRadius: '4px',
                background: threatStyle.bg, color: threatStyle.color, border: `1px solid ${threatStyle.border}`,
                display: 'inline-flex', alignItems: 'center', gap: '5px'
              }}>
                <ThreatIcon size={12} />
                {classification}
              </span>

              {/* Advanced Analysis Trigger */}
              <button
                onClick={() => setAdvancedOpen(true)}
                className="btn btn-secondary"
                style={{
                  padding: '5px 12px',
                  fontSize: '0.78rem',
                  gap: '6px',
                  color: '#c084fc',
                  borderColor: 'rgba(168,85,247,0.3)',
                }}
              >
                <Cpu size={13} />
                Advanced Analysis
              </button>

              {/* PDF Report */}
              <a
                href={getReportDownloadUrl(currentAnalysisId, 'pdf')}
                target="_blank"
                rel="noreferrer"
                className="btn btn-secondary"
                style={{ padding: '5px 10px', fontSize: '0.74rem', textDecoration: 'none', gap: '4px' }}
              >
                <Download size={12} />
                Report
              </a>
            </>
          )}
        </div>
      </div>

      {/* ── Main Body ── */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        
        {/* Loading State */}
        {loading && !analysisResult ? (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '20px' }}>
            <RefreshCw size={36} color="var(--accent-cyan)" style={{ animation: 'spin 1.5s linear infinite' }} />
            <div style={{ textAlign: 'center' }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 800, marginBottom: '8px' }}>Analyzing…</h3>
              <p style={{ fontSize: '0.84rem', color: 'var(--text-muted)', margin: 0 }}>
                Finding hidden code → Decoding payloads → Reconstructing structure → Assessing intent
              </p>
            </div>
          </div>
        ) : error ? (
          <div style={{ padding: '60px 24px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
            <AlertCircle size={44} color="var(--status-error)" style={{ marginBottom: '14px' }} />
            <h3 style={{ fontSize: '1.1rem', fontWeight: 800, marginBottom: '6px' }}>Analysis could not be completed</h3>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', maxWidth: '440px', marginBottom: '20px' }}>
              {error}
            </p>
            <button onClick={onBack} className="btn btn-primary" style={{ padding: '8px 22px' }}>
              Try Again
            </button>
          </div>
        ) : (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
            
            {/* ── The 3 Primary Result Tabs (Summary, Code, Evidence) ── */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              background: 'var(--bg-card)',
              borderBottom: '1px solid var(--border-color)',
              padding: '0 24px',
              height: '44px',
              flexShrink: 0,
            }}>
              <div style={{ display: 'flex', gap: '4px' }}>
                {[
                  { id: 'summary',  label: 'Summary',  icon: BookOpen },
                  { id: 'code',     label: 'Code',     icon: Code2 },
                  { id: 'evidence', label: 'Evidence', icon: ShieldCheck },
                ].map(({ id, label, icon: Icon }) => (
                  <button
                    key={id}
                    onClick={() => setActiveTab(id)}
                    className={`nav-item ${activeTab === id ? 'active' : ''}`}
                    style={{ padding: '7px 16px', fontSize: '0.82rem', fontWeight: 600 }}
                  >
                    <Icon size={14} />
                    {label}
                  </button>
                ))}
              </div>
            </div>

            {/* ── Tab Content Area ── */}
            <div style={{ flex: 1, overflowY: 'auto' }}>
              
              {/* TAB 1: SUMMARY (SOC TRIAGE VIEW) */}
              {activeTab === 'summary' && (
                <div style={{ maxWidth: '820px', margin: '0 auto', padding: '28px 24px', display: 'flex', flexDirection: 'column', gap: '22px' }}>
                  
                  {/* 1. PROGRAM ASSESSMENT BOX */}
                  <div style={{
                    background: 'var(--bg-card)',
                    border: `1px solid ${threatStyle.border}`,
                    borderRadius: '10px',
                    padding: '20px 24px',
                    boxShadow: 'var(--shadow-subtle)',
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
                      <div style={{ fontSize: '0.74rem', fontWeight: 800, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                        PROGRAM ASSESSMENT & TRIAGE POLICY
                      </div>
                      <button
                        onClick={handleOpenWhy}
                        style={{
                          background: 'transparent',
                          border: 'none',
                          color: 'var(--accent-cyan)',
                          fontSize: '0.78rem',
                          fontWeight: 700,
                          cursor: 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px',
                        }}
                      >
                        <HelpCircle size={13} />
                        Policy & Why?
                      </button>
                    </div>

                    {/* Three Separated Metrics Grid: Maliciousness vs Obfuscation vs Behavior Confidence */}
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
                      gap: '12px',
                      marginBottom: '16px',
                    }}>
                      {/* Metric 1: Maliciousness Verdict & Subtype */}
                      <div style={{
                        background: 'var(--bg-secondary)',
                        border: `1px solid ${threatStyle.border}`,
                        borderRadius: '8px',
                        padding: '12px 14px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '4px',
                      }}>
                        <span style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                          MALICIOUSNESS VERDICT
                        </span>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                          <span style={{
                            fontSize: '1rem',
                            fontWeight: 900,
                            color: threatStyle.color,
                            letterSpacing: '0.02em',
                          }}>
                            {classification}
                          </span>
                          {threatSubtype && threatSubtype !== 'Benign Computational Logic' && (
                            <span style={{
                              fontSize: '0.68rem',
                              fontWeight: 800,
                              padding: '2px 6px',
                              borderRadius: '4px',
                              background: 'rgba(239, 68, 68, 0.2)',
                              color: '#ef4444',
                              border: '1px solid rgba(239, 68, 68, 0.4)',
                              fontFamily: 'var(--font-mono)',
                            }}>
                              {threatSubtype}
                            </span>
                          )}
                        </div>
                        <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                          Confidence: <strong style={{ color: 'var(--text-primary)' }}>{maliciousnessConfidence}</strong>
                        </span>
                      </div>

                      {/* Metric 2: Obfuscation Confidence & Score */}
                      <div style={{
                        background: 'var(--bg-secondary)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        padding: '12px 14px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '4px',
                      }}>
                        <span style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                          OBFUSCATION SCORE
                        </span>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{
                            fontSize: '1rem',
                            fontWeight: 900,
                            color: obfuscationScore > 70 ? 'var(--status-warning)' : 'var(--text-primary)',
                            fontFamily: 'var(--font-mono)',
                          }}>
                            {obfuscationScore}%
                          </span>
                          <span style={{
                            fontSize: '0.68rem',
                            fontWeight: 700,
                            padding: '2px 6px',
                            borderRadius: '4px',
                            background: 'var(--bg-elevated)',
                            color: 'var(--text-secondary)',
                            border: '1px solid var(--border-color)',
                          }}>
                            {obfuscationConfidence} CONFIDENCE
                          </span>
                        </div>
                        <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                          Measures complexity, not maliciousness
                        </span>
                      </div>

                      {/* Metric 3: Behavior Identification Confidence */}
                      <div style={{
                        background: 'var(--bg-secondary)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        padding: '12px 14px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '4px',
                      }}>
                        <span style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                          BEHAVIOR IDENTIFICATION
                        </span>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{
                            fontSize: '1rem',
                            fontWeight: 900,
                            color: 'var(--accent-cyan)',
                          }}>
                            {behaviorConfidence}
                          </span>
                          <span style={{
                            fontSize: '0.68rem',
                            fontWeight: 700,
                            padding: '2px 6px',
                            borderRadius: '4px',
                            background: 'rgba(0, 240, 255, 0.1)',
                            color: 'var(--accent-cyan)',
                            border: '1px solid rgba(0, 240, 255, 0.25)',
                          }}>
                            AST VERIFIED
                          </span>
                        </div>
                        <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                          Evidence-backed static AST call graph
                        </span>
                      </div>
                    </div>

                    <p style={{ fontSize: '0.94rem', color: 'var(--text-primary)', lineHeight: 1.6, margin: 0, fontWeight: 500 }}>
                      {intentSummary}
                    </p>

                    {/* Potential Impact Alert */}
                    {potentialImpact && (
                      <div style={{
                        marginTop: '14px',
                        padding: '12px 16px',
                        background: classification === 'LIKELY MALICIOUS' ? 'rgba(239, 68, 68, 0.08)' : 'rgba(245, 158, 11, 0.08)',
                        borderLeft: `3px solid ${classification === 'LIKELY MALICIOUS' ? 'var(--status-error)' : 'var(--status-warning)'}`,
                        borderRadius: '0 6px 6px 0',
                        fontSize: '0.84rem',
                        color: 'var(--text-secondary)',
                        lineHeight: 1.5,
                      }}>
                        <strong style={{ color: classification === 'LIKELY MALICIOUS' ? 'var(--status-error)' : 'var(--status-warning)', display: 'block', marginBottom: '2px' }}>
                          POTENTIAL FORENSIC IMPACT:
                        </strong>
                        {potentialImpact}
                      </div>
                    )}
                  </div>

                  {/* AI-ASSISTED SEMANTIC EXPLANATION (Privacy-Governed) */}
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                      <h2 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--text-muted)', margin: 0, display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <Cpu size={14} color="var(--accent-cyan)" />
                        AI SEMANTIC RECONSTRUCTION & FORENSIC EXPLANATION
                      </h2>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{
                          fontSize: '0.72rem', padding: '2px 8px', borderRadius: '4px', fontFamily: 'var(--font-mono)',
                          background: activeLlm?.status === 'completed' ? 'rgba(16, 185, 129, 0.15)' : 'var(--bg-secondary)',
                          color: activeLlm?.status === 'completed' ? 'var(--status-success)' : 'var(--text-muted)',
                          border: '1px solid var(--border-color)'
                        }}>
                          {activeLlm?.provider === 'gemini' ? 'Gemini 1.5 Flash' :
                           activeLlm?.provider === 'ollama' ? 'Ollama Local' :
                           activeLlm?.provider === 'openai_compatible' ? 'OpenAI-Compatible' :
                           'Local-Only (Deterministic)'}
                        </span>
                        <button
                          onClick={handleRefreshLlm}
                          disabled={refreshingLlm}
                          className="btn btn-secondary"
                          style={{ padding: '3px 8px', fontSize: '0.72rem', gap: '4px' }}
                          title="Refresh AI Explanation"
                        >
                          <RefreshCw size={11} style={{ animation: refreshingLlm ? 'spin 1.2s linear infinite' : 'none' }} />
                          {refreshingLlm ? 'Analyzing...' : 'Refresh'}
                        </button>
                      </div>
                    </div>

                    <div style={{
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px 20px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '12px',
                    }}>
                      <div style={{ fontSize: '0.88rem', color: 'var(--text-primary)', lineHeight: 1.6 }}>
                        {activeLlm?.summary || 'Deterministic static analysis completed. AI explanation is operating in local-only mode.'}
                      </div>

                      {/* Identified Techniques */}
                      {activeLlm?.identified_techniques && activeLlm.identified_techniques.length > 0 && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          <span style={{ fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                            Identified Techniques
                          </span>
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                            {activeLlm.identified_techniques.map((tech, idx) => (
                              <span key={idx} style={{
                                fontSize: '0.75rem', padding: '2px 8px', borderRadius: '4px',
                                background: 'rgba(0, 240, 255, 0.08)', color: 'var(--accent-cyan)',
                                border: '1px solid rgba(0, 240, 255, 0.2)', fontFamily: 'var(--font-mono)'
                              }}>
                                {tech}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Supporting Evidence */}
                      {activeLlm?.supporting_evidence && activeLlm.supporting_evidence.length > 0 && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          <span style={{ fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                            Supporting Forensic Evidence
                          </span>
                          <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                            {activeLlm.supporting_evidence.map((ev, idx) => (
                              <li key={idx}>{ev}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Limitations & Safeguards */}
                      {activeLlm?.limitations && activeLlm.limitations.length > 0 && (
                        <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)', borderTop: '1px solid var(--border-color)', paddingTop: '8px' }}>
                          <strong>Limitations:</strong> {activeLlm.limitations.join(' • ')}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* 2. WHAT IT DOES / KEY ACTIVITIES */}
                  <div>
                    <h2 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '10px' }}>
                      WHAT IT DOES
                    </h2>
                    <div style={{
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px 20px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '8px',
                    }}>
                      {keyActivities.map((step, idx) => {
                        const stepNum = idx + 1;
                        const stepText = step.includes('.') ? step.substring(step.indexOf('.') + 1).trim() : step;
                        return (
                          <div key={idx} style={{ display: 'flex', alignItems: 'baseline', gap: '8px', fontSize: '0.88rem' }}>
                            <span style={{ color: 'var(--status-success)', fontWeight: 700 }}>{stepNum}.</span>
                            <span style={{ color: 'var(--text-primary)', lineHeight: 1.5 }}>{stepText}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* 3. WHY IT WAS FLAGGED (Only if relevant) */}
                  {whyFlagged && whyFlagged.length > 0 && (
                    <div>
                      <h2 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '10px' }}>
                        WHY IT WAS FLAGGED
                      </h2>
                      <div style={{
                        background: 'var(--bg-card)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        padding: '14px 18px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '6px',
                      }}>
                        {whyFlagged.map((flag, idx) => (
                          <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
                            <span style={{ color: threatStyle.color }}>•</span>
                            <span>{flag}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 4. WHAT WAS RECOVERED */}
                  <div>
                    <h2 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '10px' }}>
                      WHAT WAS RECOVERED
                    </h2>
                    <div style={{
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '14px 18px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '6px',
                    }}>
                      {whatWasRecovered.map((item, idx) => (
                        <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.86rem', color: 'var(--status-success)' }}>
                          <span>✓</span>
                          <span style={{ color: 'var(--text-primary)' }}>{item}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* 5. INDICATORS (Only non-empty categories) */}
                  {Object.keys(indicators).length > 0 && (
                    <div>
                      <h2 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '10px' }}>
                        INDICATORS
                      </h2>
                      <div style={{
                        background: 'var(--bg-card)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        padding: '14px 18px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '8px',
                      }}>
                        {indicators.urls && indicators.urls.length > 0 && (
                          <div style={{ fontSize: '0.84rem' }}>
                            <span style={{ color: 'var(--text-muted)', fontWeight: 700 }}>URLs: </span>
                            {indicators.urls.map((u, i) => (
                              <code key={i} style={{ color: 'var(--accent-cyan)', background: 'var(--bg-secondary)', padding: '2px 6px', borderRadius: '4px', marginRight: '6px', wordBreak: 'break-all' }}>
                                {u}
                              </code>
                            ))}
                          </div>
                        )}
                        {indicators.ips && indicators.ips.length > 0 && (
                          <div style={{ fontSize: '0.84rem' }}>
                            <span style={{ color: 'var(--text-muted)', fontWeight: 700 }}>IP Addresses: </span>
                            {indicators.ips.map((ip, i) => (
                              <code key={i} style={{ color: '#c084fc', background: 'var(--bg-secondary)', padding: '2px 6px', borderRadius: '4px', marginRight: '6px' }}>
                                {ip}
                              </code>
                            ))}
                          </div>
                        )}
                        {indicators.file_paths && indicators.file_paths.length > 0 && (
                          <div style={{ fontSize: '0.84rem' }}>
                            <span style={{ color: 'var(--text-muted)', fontWeight: 700 }}>File Paths: </span>
                            {indicators.file_paths.map((fp, i) => (
                              <code key={i} style={{ color: 'var(--text-secondary)', background: 'var(--bg-secondary)', padding: '2px 6px', borderRadius: '4px', marginRight: '6px' }}>
                                {fp}
                              </code>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* 6. UNCERTAINTIES */}
                  {uncertainties && uncertainties.length > 0 && (
                    <div style={{
                      padding: '14px 18px',
                      background: 'var(--bg-secondary)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                    }}>
                      <div style={{ fontSize: '0.74rem', fontWeight: 800, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '6px' }}>
                        UNCERTAINTIES
                      </div>
                      <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                        {uncertainties.join(' ')}
                      </div>
                    </div>
                  )}

                  {/* Actions & Safety Disclaimer */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '10px', marginTop: '6px' }}>
                    <div style={{ display: 'flex', gap: '10px' }}>
                      <button
                        onClick={() => setActiveTab('code')}
                        className="btn btn-primary"
                        style={{ padding: '8px 18px', fontSize: '0.82rem' }}
                      >
                        View Reconstructed Code
                      </button>
                      <button
                        onClick={() => setActiveTab('evidence')}
                        className="btn btn-secondary"
                        style={{ padding: '8px 18px', fontSize: '0.82rem' }}
                      >
                        View Evidence
                      </button>
                    </div>

                    <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                      Static assessment only. The submitted program was not executed.
                    </span>
                  </div>

                </div>
              )}

              {/* TAB 2: CODE */}
              {activeTab === 'code' && (
                <div style={{ maxWidth: '900px', margin: '0 auto', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                  
                  {/* Code Header Bar */}
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    background: 'var(--bg-card)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '8px',
                    padding: '8px 14px',
                  }}>
                    {/* Mode Toggle */}
                    <div style={{ display: 'flex', gap: '6px' }}>
                      <button
                        onClick={() => setCodeViewMode('reconstructed')}
                        className={codeViewMode === 'reconstructed' ? 'btn btn-primary' : 'btn btn-secondary'}
                        style={{ padding: '5px 12px', fontSize: '0.78rem' }}
                      >
                        Reconstructed
                      </button>
                      <button
                        onClick={() => setCodeViewMode('original')}
                        className={codeViewMode === 'original' ? 'btn btn-primary' : 'btn btn-secondary'}
                        style={{ padding: '5px 12px', fontSize: '0.78rem' }}
                      >
                        Original
                      </button>
                      <button
                        onClick={() => setCodeViewMode('diff')}
                        className={codeViewMode === 'diff' ? 'btn btn-primary' : 'btn btn-secondary'}
                        style={{ padding: '5px 12px', fontSize: '0.78rem', gap: '4px' }}
                      >
                        <Columns size={12} />
                        Show changes
                      </button>
                    </div>

                    {/* Actions */}
                    {codeViewMode !== 'diff' && (
                      <div style={{ display: 'flex', gap: '6px' }}>
                        <button
                          onClick={handleCopyCode}
                          className="btn btn-primary"
                          style={{ padding: '5px 12px', fontSize: '0.78rem', gap: '5px' }}
                        >
                          {copiedCode ? <Check size={12} /> : <Copy size={12} />}
                          {copiedCode ? 'Copied' : 'Copy Code'}
                        </button>
                        <button
                          onClick={handleDownloadCode}
                          className="btn btn-secondary"
                          style={{ padding: '5px 10px', fontSize: '0.75rem', gap: '4px' }}
                        >
                          <Download size={12} />
                          .py
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Code Viewer or Diff */}
                  {codeViewMode === 'diff' ? (
                    <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', overflow: 'hidden', height: '450px' }}>
                      <DiffViewer
                        obfuscatedCode={analysisResult?.input_code || sourceCode || ''}
                        reconstructedCode={analysisResult?.reconstruction_info?.reconstructed_code || ''}
                        referenceCode={analysisResult?.reference_code || ''}
                        hasReference={Boolean(analysisResult?.reference_code)}
                      />
                    </div>
                  ) : (
                    <div style={{
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      overflow: 'hidden',
                    }}>
                      <pre style={{
                        margin: 0,
                        padding: '18px 20px',
                        fontFamily: 'var(--font-mono)',
                        fontSize: '0.86rem',
                        lineHeight: 1.6,
                        color: 'var(--text-primary)',
                        overflowX: 'auto',
                        minHeight: '220px',
                      }}>
                        <code>{activeCode}</code>
                      </pre>
                    </div>
                  )}

                  {/* In Simple Terms */}
                  {whatItDoes.functions && whatItDoes.functions.length > 0 && (
                    <div style={{
                      background: 'var(--bg-secondary)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px 20px',
                    }}>
                      <div style={{ fontSize: '0.74rem', fontWeight: 800, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '8px' }}>
                        In Simple Terms: Recovered Function Purpose
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {whatItDoes.functions.map((fn, idx) => (
                          <div key={idx} style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                            <strong style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>{fn.name}()</strong>: {fn.purpose}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 3: EVIDENCE */}
              {activeTab === 'evidence' && (
                <div style={{ maxWidth: '820px', margin: '0 auto', padding: '28px 24px', display: 'flex', flexDirection: 'column', gap: '22px' }}>
                  
                  <div>
                    <h2 style={{ fontSize: '1rem', fontWeight: 800, letterSpacing: '0.04em', textTransform: 'uppercase', marginBottom: '6px' }}>
                      Static Evidence & Behavioral Provenance
                    </h2>
                    <p style={{ fontSize: '0.84rem', color: 'var(--text-muted)', margin: 0 }}>
                      Evidence-backed findings, static call relationships, and forensic limitations. Analyzed statically without runtime detonation.
                    </p>
                  </div>

                  {/* 1. DETAILED BEHAVIORAL FINDINGS (EVIDENCE CARDS) */}
                  {detailedFindings && detailedFindings.length > 0 && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        <h3 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.05em', textTransform: 'uppercase', color: 'var(--text-muted)', margin: 0, display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <ShieldCheck size={14} color="var(--accent-cyan)" />
                          IDENTIFIED BEHAVIORS & SOURCE ATTRIBUTION ({detailedFindings.length})
                        </h3>
                      </div>

                      {detailedFindings.map((finding, idx) => {
                        const sevStyle = getSeverityStyle(finding.severity);
                        return (
                          <div
                            key={idx}
                            style={{
                              background: 'var(--bg-card)',
                              border: `1px solid ${sevStyle.border}`,
                              borderRadius: '8px',
                              padding: '16px 18px',
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '10px',
                            }}
                          >
                            {/* Card Header: Title + Severity */}
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                              <div style={{ fontSize: '0.92rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                                {finding.behavior_name}
                              </div>
                              <span style={{
                                fontSize: '0.68rem',
                                fontWeight: 800,
                                padding: '2px 8px',
                                borderRadius: '4px',
                                background: sevStyle.bg,
                                color: sevStyle.color,
                                border: `1px solid ${sevStyle.border}`,
                                letterSpacing: '0.04em',
                              }}>
                                {finding.severity}
                              </span>
                            </div>

                            {/* Attribution Row: Function, Location, Verification Type, Confidence */}
                            <div style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: '12px',
                              flexWrap: 'wrap',
                              fontSize: '0.78rem',
                              color: 'var(--text-muted)',
                              background: 'var(--bg-secondary)',
                              padding: '6px 10px',
                              borderRadius: '6px',
                            }}>
                              <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                                <FileCode size={13} color="var(--accent-cyan)" />
                                Function: <strong style={{ color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)' }}>{finding.supporting_function || 'global'}</strong>
                              </span>
                              <span>•</span>
                              <span>
                                Location: <strong style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>{finding.line_numbers && finding.line_numbers.length > 0 ? `Lines ${finding.line_numbers.join(', ')}` : 'Module-level'}</strong>
                              </span>
                              <span>•</span>
                              <span style={{ color: 'var(--status-success)', fontWeight: 600 }}>
                                {finding.verification_type || 'Confirmed Statically'}
                              </span>
                              <span>•</span>
                              <span>
                                Confidence: <strong style={{ color: 'var(--text-primary)' }}>{finding.evidence_confidence || 'HIGH'}</strong>
                              </span>
                            </div>

                            {/* Relevant APIs */}
                            {finding.relevant_apis && finding.relevant_apis.length > 0 && (
                              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                                <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                                  Relevant APIs:
                                </span>
                                {finding.relevant_apis.map((api, aIdx) => (
                                  <span
                                    key={aIdx}
                                    style={{
                                      fontSize: '0.72rem',
                                      padding: '2px 6px',
                                      borderRadius: '4px',
                                      background: 'var(--bg-elevated)',
                                      color: 'var(--accent-cyan)',
                                      border: '1px solid var(--border-color)',
                                      fontFamily: 'var(--font-mono)',
                                    }}
                                  >
                                    {api}
                                  </span>
                                ))}
                              </div>
                            )}

                            {/* Why It Matters */}
                            {finding.why_it_matters && (
                              <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                                <strong style={{ color: 'var(--text-primary)' }}>Forensic Significance: </strong>
                                {finding.why_it_matters}
                              </div>
                            )}

                            {/* Limitations & Alternative Explanations */}
                            {finding.limitations_and_alternatives && (
                              <div style={{
                                fontSize: '0.74rem',
                                color: 'var(--text-muted)',
                                borderTop: '1px solid var(--border-color)',
                                paddingTop: '8px',
                                lineHeight: 1.4,
                              }}>
                                <strong>Limitations & Alternatives: </strong>
                                {finding.limitations_and_alternatives}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* 2. STATIC EXECUTION-FLOW NARRATIVE */}
                  {executionFlowSummary && (
                    <div style={{
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px 20px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '8px',
                    }}>
                      <div style={{ fontSize: '0.82rem', fontWeight: 800, color: 'var(--accent-cyan)', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <Terminal size={14} />
                        STATIC EXECUTION-FLOW NARRATIVE
                      </div>
                      <p style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', lineHeight: 1.6, margin: 0 }}>
                        {executionFlowSummary}
                      </p>
                    </div>
                  )}

                  {/* 3. DATA-FLOW & CALL RELATIONSHIPS */}
                  {dataFlowRelationships && dataFlowRelationships.length > 0 && (
                    <div style={{
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px 20px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '10px',
                    }}>
                      <div style={{ fontSize: '0.82rem', fontWeight: 800, color: 'var(--accent-cyan)', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <GitBranch size={14} />
                        DATA-FLOW & CALL RELATIONSHIPS ({dataFlowRelationships.length})
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {dataFlowRelationships.map((rel, idx) => (
                          <div
                            key={idx}
                            style={{
                              padding: '10px 12px',
                              background: 'var(--bg-secondary)',
                              border: '1px solid var(--border-color)',
                              borderRadius: '6px',
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '4px',
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', fontSize: '0.8rem' }}>
                              <code style={{ color: 'var(--accent-cyan)', fontWeight: 700 }}>{rel.source_function}()</code>
                              <span style={{ color: 'var(--text-muted)' }}>→</span>
                              <code style={{ color: '#c084fc', fontWeight: 700 }}>{rel.target_function}()</code>
                              <span style={{
                                fontSize: '0.66rem',
                                padding: '1px 6px',
                                borderRadius: '4px',
                                background: 'var(--bg-elevated)',
                                color: 'var(--text-muted)',
                                border: '1px solid var(--border-color)',
                                textTransform: 'uppercase',
                              }}>
                                {rel.relationship}
                              </span>
                            </div>
                            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                              {rel.description}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 4. UNINVOKED CAPABILITIES & UNUSED IMPORTS */}
                  {unusedImports && unusedImports.length > 0 && (
                    <div style={{
                      background: 'rgba(245, 158, 11, 0.06)',
                      border: '1px solid rgba(245, 158, 11, 0.25)',
                      borderRadius: '8px',
                      padding: '14px 18px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '6px',
                    }}>
                      <div style={{ fontSize: '0.82rem', fontWeight: 800, color: 'var(--status-warning)', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <AlertTriangle size={14} />
                        UNINVOKED CAPABILITIES & UNUSED IMPORTS ({unusedImports.length})
                      </div>
                      <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', margin: 0, lineHeight: 1.5 }}>
                        The following modules were imported in the AST, but never invoked in the analyzed call graph. DISSECT treats these as uninvoked capabilities and <strong>does not claim runtime execution</strong> (e.g. no network traffic is claimed for unused network libraries):
                      </p>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                        {unusedImports.map((u, idx) => (
                          <span
                            key={idx}
                            style={{
                              fontSize: '0.74rem',
                              padding: '2px 8px',
                              borderRadius: '4px',
                              background: 'var(--bg-secondary)',
                              color: 'var(--status-warning)',
                              border: '1px solid rgba(245, 158, 11, 0.3)',
                              fontFamily: 'var(--font-mono)',
                            }}
                          >
                            {typeof u === 'string' ? u : `${u.module || u}${u.line_number ? ` (Line ${u.line_number})` : ''}`}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 5. 9 BEHAVIOR CATEGORIES DETECTED */}
                  {threatAssessment.behaviors_by_category && Object.keys(threatAssessment.behaviors_by_category).length > 0 && (
                    <div>
                      <h3 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.05em', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '10px' }}>
                        OPERATIONAL DOMAIN CLASSIFICATIONS
                      </h3>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        {Object.entries(threatAssessment.behaviors_by_category).map(([cat, items]) => (
                          <div key={cat} style={{
                            padding: '14px 18px',
                            background: 'var(--bg-card)',
                            border: '1px solid var(--border-color)',
                            borderRadius: '8px',
                          }}>
                            <div style={{ fontSize: '0.86rem', fontWeight: 800, color: 'var(--accent-cyan)', marginBottom: '6px' }}>
                              {cat}
                            </div>
                            {items.map((it, idx) => (
                              <div key={idx} style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>
                                <div>• {it.description}</div>
                                {it.evidence && it.evidence.length > 0 && (
                                  <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.74rem', color: 'var(--text-muted)', marginLeft: '12px', marginTop: '2px' }}>
                                    Evidence: {it.evidence.join(', ')}
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 6. ANALYST RECOMMENDATIONS */}
                  {analystRecommendations && analystRecommendations.length > 0 && (
                    <div style={{
                      background: 'var(--bg-card)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px 20px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '8px',
                    }}>
                      <div style={{ fontSize: '0.82rem', fontWeight: 800, color: 'var(--status-success)', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <CheckCircle size={14} />
                        ANALYST RECOMMENDATIONS & FORENSIC NEXT STEPS
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {analystRecommendations.map((rec, idx) => (
                          <div key={idx} style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                            <span style={{ color: 'var(--status-success)', fontWeight: 800 }}>•</span>
                            <span>{rec}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 7. METHODOLOGY SAFEGUARDS & LIMITATIONS */}
                  <div style={{
                    padding: '14px 18px',
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border-color)',
                    borderRadius: '8px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '6px',
                  }}>
                    <div style={{ fontSize: '0.76rem', fontWeight: 800, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Info size={13} />
                      STATIC ANALYSIS METHODOLOGY & SAFEGUARDS
                    </div>
                    <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.78rem', color: 'var(--text-muted)', lineHeight: 1.5 }}>
                      <li>DISSECT analyzes code strictly statically via Python Abstract Syntax Trees (AST) and symbolic deobfuscation.</li>
                      <li>The target program was never detonated, interpreted, or allowed to communicate with external networks.</li>
                      <li>Presence of an API or import reflects capability; absence of runtime traces is inherent to static analysis.</li>
                    </ul>
                  </div>

                  {/* Transformation Records */}
                  <div>
                    <h3 style={{ fontSize: '0.85rem', fontWeight: 800, letterSpacing: '0.05em', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '10px' }}>
                      Transformation Steps
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {[
                        { title: 'Hidden Python code recovered', desc: 'Extracted and decoded static string/byte constants without execution.' },
                        { title: 'Known values resolved', desc: 'Evaluated deterministic math, bitwise XOR, and string operations into concrete constants.' },
                        { title: 'Program structure restored', desc: 'Inlined secondary syntax trees and normalized mangled identifier names.' },
                        { title: 'Wrapper removed', desc: 'Eliminated unnecessary exec() and dynamic lambda wrappers.' },
                      ].map((item, idx) => (
                        <div key={idx} style={{
                          padding: '12px 16px',
                          background: 'var(--bg-secondary)',
                          border: '1px solid var(--border-color)',
                          borderRadius: '6px',
                        }}>
                          <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '2px' }}>
                            ✓ {item.title}
                          </div>
                          <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                            {item.desc}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                </div>
              )}

            </div>
          </div>
        )}
      </div>

      {/* ── Advanced Technical Modal ── */}
      <AdvancedAnalysisModal
        isOpen={advancedOpen}
        onClose={() => setAdvancedOpen(false)}
        analysisResult={analysisResult}
      />

      {/* ── Why Modal ── */}
      <WhyModal
        isOpen={Boolean(activeWhyData)}
        onClose={() => setActiveWhyData(null)}
        data={activeWhyData}
      />
    </div>
  );
}
