import React, { useState } from 'react';
import { 
  FileText, Download, CheckCircle2, Award, ClipboardCheck, 
  Printer, Share2, Shield, AlertCircle, FileCode, Sparkles
} from 'lucide-react';
import { getReportDownloadUrl } from '../services/api';

export default function ReportsView({ currentAnalysisId }) {
  const [activeAnalysisId, setActiveAnalysisId] = useState(currentAnalysisId || 'demo_latest');
  
  // Human Evaluation Rubric state
  const [rubricScores, setRubricScores] = useState({
    readability: 4,
    cf_recovery: 4,
    identifier_semantics: 4,
    behavioral_equivalence: 5,
    forensic_utility: 5,
  });
  const [evaluatorNotes, setEvaluatorNotes] = useState(
    "Significant recovery of original control flow and semantic function signatures. Loop unrolling and opaque predicates cleanly eliminated without syntactic degradation."
  );
  const [evaluatorName, setEvaluatorName] = useState("Lead Reverse Engineer");

  const rubricDimensions = [
    {
      id: 'readability',
      title: 'Syntactic Readability & Cleanliness',
      desc: 'Absence of mangled strings, opaque junk expressions, and nested wrappers. Formatting adheres to PEP 8 standards.',
      weight: '20%'
    },
    {
      id: 'cf_recovery',
      title: 'Control-Flow Logic Structure',
      desc: 'Accurate preservation of branching, loops, and conditions without state machine dispatch bottlenecks.',
      weight: '25%'
    },
    {
      id: 'identifier_semantics',
      title: 'Identifier & Variable Naming',
      desc: 'Quality of reconstructed identifier names reflecting operational intent rather than hex or random tokens.',
      weight: '20%'
    },
    {
      id: 'behavioral_equivalence',
      title: 'Behavioral Equivalence Preservation',
      desc: 'Input/output execution guarantees and operational semantics remain unaltered from clean ground truth.',
      weight: '20%'
    },
    {
      id: 'forensic_utility',
      title: 'Security & Forensic Utility',
      desc: 'Clarity of extracted IOCs, API call categorization, and neutral behavioral explanation utility for analysts.',
      weight: '15%'
    }
  ];

  const handleScoreChange = (dimId, score) => {
    setRubricScores(prev => ({ ...prev, [dimId]: score }));
  };

  const calculateOverallRubric = () => {
    const total = (
      rubricScores.readability * 0.20 +
      rubricScores.cf_recovery * 0.25 +
      rubricScores.identifier_semantics * 0.20 +
      rubricScores.behavioral_equivalence * 0.20 +
      rubricScores.forensic_utility * 0.15
    );
    return total.toFixed(2);
  };

  const handleExportEvaluation = () => {
    const evalData = {
      analysis_id: activeAnalysisId,
      evaluator: evaluatorName,
      evaluated_at: new Date().toISOString(),
      rubric_scores: rubricScores,
      overall_weighted_score: calculateOverallRubric(),
      notes: evaluatorNotes,
      standard: "DISSECT Human Evaluation Standard v1.0"
    };

    const blob = new Blob([JSON.stringify(evalData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `human_eval_${activeAnalysisId}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '36px 48px', maxWidth: '1400px', margin: '0 auto', width: '100%' }}>
      {/* Header */}
      <div style={{ marginBottom: '32px' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '4px 10px', background: 'var(--accent-cyan-dim)', border: '1px solid var(--accent-cyan-glow)', borderRadius: '16px', marginBottom: '12px' }}>
          <FileText size={14} color="var(--accent-cyan)" />
          <span style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: '0.06em', color: 'var(--accent-cyan)', textTransform: 'uppercase' }}>
            Forensic Documentation &amp; Evaluation Suite
          </span>
        </div>
        <h1 style={{ fontSize: '2.2rem', fontWeight: 800, margin: '0 0 8px', letterSpacing: '-0.02em' }}>
          Reports &amp; Human Evaluation
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem', margin: 0, maxWidth: '800px' }}>
          Export comprehensive 14-section forensic dossiers in HTML, JSON, or PDF format, and record qualitative analyst evaluations using the peer-review scoring rubric.
        </p>
      </div>

      {/* Report Export Cards */}
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '8px',
        padding: '24px',
        marginBottom: '36px'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
          <div>
            <h2 style={{ fontSize: '1.15rem', fontWeight: 700, margin: 0 }}>
              Export Forensic Analysis Dossier
            </h2>
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
              Target Analysis ID: <code style={{ color: 'var(--accent-cyan)' }}>{activeAnalysisId}</code>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Change ID:</span>
            <input
              type="text"
              value={activeAnalysisId}
              onChange={(e) => setActiveAnalysisId(e.target.value)}
              placeholder="e.g. analysis_abc123"
              style={{
                background: 'var(--bg-dark)',
                color: 'var(--text-primary)',
                border: '1px solid var(--border-color)',
                borderRadius: '4px',
                padding: '6px 10px',
                fontSize: '0.82rem',
                fontFamily: 'var(--font-mono)'
              }}
            />
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
          {/* HTML Dossier */}
          <div style={{
            background: 'var(--bg-dark)',
            border: '1px solid var(--border-color)',
            borderRadius: '6px',
            padding: '20px',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between'
          }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                <FileCode size={20} color="var(--accent-cyan)" />
                <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Standalone HTML Report</h3>
              </div>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: '0 0 16px' }}>
                Self-contained, interactive dossier with embedded CSS, diff tables, and confidence charts. No external dependencies required.
              </p>
            </div>
            <a
              href={getReportDownloadUrl(activeAnalysisId, 'html')}
              target="_blank"
              rel="noreferrer"
              className="btn btn-primary"
              style={{ padding: '8px 14px', fontSize: '0.82rem', textDecoration: 'none', textAlign: 'center' }}
            >
              <Download size={14} />
              Download HTML (.html)
            </a>
          </div>

          {/* JSON Telemetry */}
          <div style={{
            background: 'var(--bg-dark)',
            border: '1px solid var(--border-color)',
            borderRadius: '6px',
            padding: '20px',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between'
          }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                <Share2 size={20} color="var(--accent-purple)" />
                <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Raw JSON Telemetry</h3>
              </div>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: '0 0 16px' }}>
                Machine-readable pipeline telemetry: all 11 stages, AST node maps, CFG adjacency matrices, and confidence weights.
              </p>
            </div>
            <a
              href={getReportDownloadUrl(activeAnalysisId, 'json')}
              target="_blank"
              rel="noreferrer"
              className="btn btn-secondary"
              style={{ padding: '8px 14px', fontSize: '0.82rem', textDecoration: 'none', textAlign: 'center' }}
            >
              <Download size={14} />
              Download JSON (.json)
            </a>
          </div>

          {/* PDF Report */}
          <div style={{
            background: 'var(--bg-dark)',
            border: '1px solid var(--border-color)',
            borderRadius: '6px',
            padding: '20px',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between'
          }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                <FileText size={20} color="var(--accent-green)" />
                <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Publication PDF Dossier</h3>
              </div>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: '0 0 16px' }}>
                Formatted PDF document compiled via ReportLab with executive summary, forensic rationale, and metadata verification.
              </p>
            </div>
            <a
              href={getReportDownloadUrl(activeAnalysisId, 'pdf')}
              target="_blank"
              rel="noreferrer"
              className="btn btn-secondary"
              style={{ padding: '8px 14px', fontSize: '0.82rem', textDecoration: 'none', textAlign: 'center' }}
            >
              <Download size={14} />
              Download PDF (.pdf)
            </a>
          </div>
        </div>
      </div>

      {/* Human Evaluation Rubric Section */}
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '8px',
        padding: '24px'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ClipboardCheck size={20} color="var(--accent-cyan)" />
              <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0 }}>
                Human Evaluation Rubric &amp; Qualitative Assessment
              </h2>
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', margin: '4px 0 0' }}>
              Standardized 5-dimension qualitative scoring protocol for peer review and blind double-verification.
            </p>
          </div>

          {/* Score Badge */}
          <div style={{
            background: 'var(--bg-dark)',
            border: '1px solid var(--accent-cyan)',
            borderRadius: '8px',
            padding: '10px 20px',
            textAlign: 'right'
          }}>
            <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600 }}>
              Weighted Human Score
            </div>
            <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)' }}>
              {calculateOverallRubric()} <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>/ 5.0</span>
            </div>
          </div>
        </div>

        {/* Evaluator Metadata Inputs */}
        <div style={{ display: 'flex', gap: '20px', marginBottom: '24px' }}>
          <div style={{ flex: 1 }}>
            <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
              Evaluator Designation / Role
            </label>
            <input
              type="text"
              value={evaluatorName}
              onChange={(e) => setEvaluatorName(e.target.value)}
              style={{
                width: '100%',
                background: 'var(--bg-dark)',
                color: 'var(--text-primary)',
                border: '1px solid var(--border-color)',
                borderRadius: '6px',
                padding: '8px 12px',
                fontSize: '0.85rem'
              }}
            />
          </div>
        </div>

        {/* Rubric Dimensions */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginBottom: '24px' }}>
          {rubricDimensions.map((dim) => (
            <div
              key={dim.id}
              style={{
                background: 'var(--bg-dark)',
                border: '1px solid var(--border-color)',
                borderRadius: '6px',
                padding: '16px 20px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}
            >
              <div style={{ maxWidth: '65%' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <h4 style={{ fontSize: '0.92rem', fontWeight: 700, margin: 0 }}>
                    {dim.title}
                  </h4>
                  <span style={{ fontSize: '0.72rem', color: 'var(--accent-purple)', fontWeight: 600 }}>
                    Weight: {dim.weight}
                  </span>
                </div>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', margin: '4px 0 0', lineHeight: 1.4 }}>
                  {dim.desc}
                </p>
              </div>

              {/* 1-5 Score Radio Selector */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                {[1, 2, 3, 4, 5].map((scoreVal) => {
                  const isSelected = rubricScores[dim.id] === scoreVal;
                  return (
                    <button
                      key={scoreVal}
                      onClick={() => handleScoreChange(dim.id, scoreVal)}
                      style={{
                        width: '36px',
                        height: '36px',
                        borderRadius: '6px',
                        border: isSelected ? '1px solid var(--accent-cyan)' : '1px solid var(--border-color)',
                        background: isSelected ? 'var(--accent-cyan-dim)' : 'var(--bg-card)',
                        color: isSelected ? 'var(--accent-cyan)' : 'var(--text-primary)',
                        fontWeight: 700,
                        fontSize: '0.85rem',
                        cursor: 'pointer',
                        transition: 'all 0.15s'
                      }}
                    >
                      {scoreVal}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>

        {/* Qualitative Notes */}
        <div style={{ marginBottom: '24px' }}>
          <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: '6px' }}>
            Qualitative Forensic Observations &amp; Semantic Notes
          </label>
          <textarea
            rows={3}
            value={evaluatorNotes}
            onChange={(e) => setEvaluatorNotes(e.target.value)}
            style={{
              width: '100%',
              background: 'var(--bg-dark)',
              color: 'var(--text-primary)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              padding: '10px 14px',
              fontSize: '0.85rem',
              lineHeight: 1.5,
              resize: 'vertical'
            }}
          />
        </div>

        {/* Action Button */}
        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
          <button
            onClick={() => window.print()}
            className="btn btn-secondary"
            style={{ padding: '8px 18px', fontSize: '0.85rem' }}
          >
            <Printer size={15} />
            Print Rubric Sheet
          </button>
          <button
            onClick={handleExportEvaluation}
            className="btn btn-primary"
            style={{ padding: '8px 18px', fontSize: '0.85rem' }}
          >
            <Award size={15} />
            Export Evaluation Protocol (.json)
          </button>
        </div>
      </div>
    </div>
  );
}
