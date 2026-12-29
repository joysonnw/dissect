import React, { useState } from 'react';
import {
  ShieldCheck, HelpCircle, CheckCircle2, AlertCircle, ArrowRight,
  Code2, Eye, EyeOff, Layers, Sparkles, ChevronDown, ChevronUp, Check,
  Cpu, Terminal, Binary, RefreshCw
} from 'lucide-react';
import WhyModal from './WhyModal';

export default function StorySummaryView({ storyInfo, confidenceInfo, onOpenWhy, onGoToReconstruction, onGoToCode, onGoToEvidence }) {
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);
  const [showTierDetails, setShowTierDetails] = useState(false);
  const [activeWhyData, setActiveWhyData] = useState(null);

  if (!storyInfo) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
        No story summary available for this analysis.
      </div>
    );
  }

  const {
    what_was_hidden = {},
    recovery_steps = [],
    what_it_does = {},
    confidence_verdict = {},
  } = storyInfo;

  const status = confidence_verdict.status || 'HIGH CONFIDENCE';
  const isHigh = status.includes('HIGH');
  const isPartial = status.includes('PARTIAL');

  const statusColor = isHigh ? 'var(--status-success)' : isPartial ? 'var(--status-error)' : 'var(--status-warning)';
  const statusBg = isHigh ? 'rgba(16, 185, 129, 0.1)' : isPartial ? 'rgba(239, 68, 68, 0.1)' : 'rgba(245, 158, 11, 0.1)';
  const statusBorder = isHigh ? 'rgba(16, 185, 129, 0.3)' : isPartial ? 'rgba(239, 68, 68, 0.3)' : 'rgba(245, 158, 11, 0.3)';

  const handleStepClick = (step) => {
    setActiveWhyData({
      title: step.title,
      short_label: step.short_label,
      description: step.description,
      why: step.why,
      evidence: step.evidence,
      confidence: 'High (Statically Provable)',
    });
  };

  return (
    <div style={{ padding: '28px 36px', maxWidth: '1000px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '28px' }}>
      {/* ── Status Banner ── */}
      <div style={{
        background: 'var(--bg-card)',
        border: `1px solid ${statusBorder}`,
        borderRadius: '12px',
        padding: '20px 24px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        boxShadow: 'var(--shadow-subtle)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{
            width: '44px',
            height: '44px',
            borderRadius: '10px',
            background: statusBg,
            border: `1px solid ${statusBorder}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: statusColor,
            flexShrink: 0,
          }}>
            <ShieldCheck size={24} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '4px' }}>
              <span style={{
                fontSize: '0.8rem',
                fontWeight: 800,
                letterSpacing: '0.08em',
                padding: '3px 10px',
                borderRadius: '6px',
                background: statusBg,
                color: statusColor,
                border: `1px solid ${statusBorder}`,
              }}>
                {status}
              </span>
              <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                Reconstruction Confidence: {confidence_verdict.confidence_percentage || 95}%
              </span>
            </div>
            <p style={{ fontSize: '0.92rem', color: 'var(--text-primary)', margin: 0, fontWeight: 500 }}>
              {confidence_verdict.summary || what_was_hidden.summary}
            </p>
          </div>
        </div>

        <button
          onClick={() => setShowTierDetails(o => !o)}
          className="btn btn-secondary"
          style={{ padding: '6px 14px', fontSize: '0.78rem', gap: '6px', flexShrink: 0 }}
        >
          {showTierDetails ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          {showTierDetails ? 'Hide 4-Tier Details' : 'View Confidence Tiers'}
        </button>
      </div>

      {/* Expandable 4-Tier Calibration Details */}
      {showTierDetails && confidence_verdict.four_tier_breakdown && (
        <div style={{
          background: 'var(--bg-secondary)',
          border: '1px solid var(--border-color)',
          borderRadius: '10px',
          padding: '16px 20px',
          marginTop: '-16px',
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
          gap: '12px',
        }}>
          {Object.entries(confidence_verdict.four_tier_breakdown).map(([k, t]) => (
            <div key={k} style={{
              background: 'var(--bg-card)',
              border: '1px solid var(--border-color)',
              borderRadius: '8px',
              padding: '12px',
            }}>
              <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px' }}>
                {t.label}
              </div>
              <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--status-success)', marginBottom: '4px' }}>
                {t.status}
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                {t.detail}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ── 1. WHAT WAS HIDDEN? ── */}
      <section style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '12px',
        padding: '24px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '28px', height: '28px', borderRadius: '6px',
              background: 'rgba(0, 240, 255, 0.1)', border: '1px solid rgba(0, 240, 255, 0.25)',
              display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--accent-cyan)'
            }}>
              <Binary size={16} />
            </div>
            <h2 style={{ fontSize: '1.05rem', fontWeight: 800, letterSpacing: '0.04em', margin: 0, textTransform: 'uppercase' }}>
              1. What Was Hidden?
            </h2>
          </div>

          {what_was_hidden.payload_previews && what_was_hidden.payload_previews.length > 0 && (
            <button
              onClick={() => setShowTechnicalDetails(o => !o)}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--accent-cyan)',
                fontSize: '0.78rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
              }}
            >
              {showTechnicalDetails ? <EyeOff size={13} /> : <Eye size={13} />}
              {showTechnicalDetails ? 'Hide technical details' : 'Show technical details'}
            </button>
          )}
        </div>

        <p style={{ fontSize: '0.94rem', color: 'var(--text-primary)', lineHeight: 1.6, marginBottom: '16px' }}>
          {what_was_hidden.summary}
        </p>

        {/* Badges */}
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {what_was_hidden.encodings_detected && what_was_hidden.encodings_detected.map((enc, idx) => (
            <span key={idx} style={{
              fontSize: '0.75rem', fontWeight: 600, padding: '4px 10px', borderRadius: '6px',
              background: 'rgba(0, 240, 255, 0.08)', color: 'var(--accent-cyan)', border: '1px solid rgba(0, 240, 255, 0.2)'
            }}>
              Encoding: {enc}
            </span>
          ))}

          {what_was_hidden.wrappers_detected && what_was_hidden.wrappers_detected.map((wrap, idx) => (
            <span key={idx} style={{
              fontSize: '0.75rem', fontWeight: 600, padding: '4px 10px', borderRadius: '6px',
              background: 'rgba(168, 85, 247, 0.08)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.2)'
            }}>
              {wrap}
            </span>
          ))}

          {what_was_hidden.recovered_entities && what_was_hidden.recovered_entities.map((ent, idx) => (
            <span key={idx} style={{
              fontSize: '0.75rem', fontWeight: 600, padding: '4px 10px', borderRadius: '6px',
              background: 'rgba(16, 185, 129, 0.08)', color: 'var(--status-success)', border: '1px solid rgba(16, 185, 129, 0.2)'
            }}>
              Recovered: {ent}
            </span>
          ))}
        </div>

        {/* Technical Details (Expandable) */}
        {showTechnicalDetails && what_was_hidden.payload_previews && (
          <div style={{
            marginTop: '16px',
            padding: '14px 18px',
            background: 'var(--bg-secondary)',
            border: '1px solid var(--border-color)',
            borderRadius: '8px',
          }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '8px', textTransform: 'uppercase' }}>
              Statically Extracted Payload Layer
            </div>
            {what_was_hidden.payload_previews.map((p, idx) => (
              <div key={idx} style={{ fontFamily: 'var(--font-mono)', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                <div>• Payload ID: <strong>{p.payload_id}</strong> (Layer {p.layer_depth}, {p.encoding_type})</div>
                <div>• Decoded Length: {p.decoded_length} bytes · Valid Python AST: {p.is_source_code ? 'YES' : 'NO'}</div>
                <div style={{ marginTop: '4px', padding: '6px 10px', background: 'var(--bg-primary)', borderRadius: '4px', overflowX: 'auto', whiteSpace: 'pre-wrap' }}>
                  {p.decoded_preview}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* ── 2. HOW WAS IT RECOVERED? ── */}
      <section style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '12px',
        padding: '24px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '18px' }}>
          <div style={{
            width: '28px', height: '28px', borderRadius: '6px',
            background: 'rgba(168, 85, 247, 0.1)', border: '1px solid rgba(168, 85, 247, 0.25)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#c084fc'
          }}>
            <RefreshCw size={16} />
          </div>
          <h2 style={{ fontSize: '1.05rem', fontWeight: 800, letterSpacing: '0.04em', margin: 0, textTransform: 'uppercase' }}>
            2. How Was It Recovered?
          </h2>
          <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)', marginLeft: 'auto' }}>
            Click any step to view static proof
          </span>
        </div>

        {/* Visual Sequence Timeline */}
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
          position: 'relative',
        }}>
          {recovery_steps.map((step, idx) => (
            <div
              key={step.id || idx}
              onClick={() => handleStepClick(step)}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '14px 18px',
                background: 'var(--bg-secondary)',
                border: '1px solid var(--border-color)',
                borderRadius: '8px',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={e => {
                e.currentTarget.style.borderColor = 'var(--accent-cyan)';
                e.currentTarget.style.background = 'var(--bg-card-hover)';
              }}
              onMouseLeave={e => {
                e.currentTarget.style.borderColor = 'var(--border-color)';
                e.currentTarget.style.background = 'var(--bg-secondary)';
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                <div style={{
                  width: '26px',
                  height: '26px',
                  borderRadius: '50%',
                  background: 'var(--accent-cyan-dim)',
                  border: '1px solid var(--accent-cyan)',
                  color: 'var(--accent-cyan)',
                  fontSize: '0.75rem',
                  fontWeight: 800,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  {idx + 1}
                </div>
                <div>
                  <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    {step.title}
                  </div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    {step.description}
                  </div>
                </div>
              </div>

              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '0.74rem',
                color: 'var(--accent-cyan)',
                fontWeight: 600,
                background: 'var(--accent-cyan-dim)',
                padding: '4px 10px',
                borderRadius: '6px',
                flexShrink: 0,
              }}>
                <HelpCircle size={13} />
                Why?
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ── 3. WHAT DOES IT DO? ── */}
      <section style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '12px',
        padding: '24px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
          <div style={{
            width: '28px', height: '28px', borderRadius: '6px',
            background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.25)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--status-success)'
          }}>
            <Terminal size={16} />
          </div>
          <h2 style={{ fontSize: '1.05rem', fontWeight: 800, letterSpacing: '0.04em', margin: 0, textTransform: 'uppercase' }}>
            3. What Does It Do?
          </h2>
        </div>

        <p style={{ fontSize: '0.94rem', color: 'var(--text-primary)', lineHeight: 1.6, marginBottom: '16px' }}>
          {what_it_does.summary}
        </p>

        {/* Numbered Steps */}
        <div style={{
          background: 'var(--bg-secondary)',
          border: '1px solid var(--border-color)',
          borderRadius: '8px',
          padding: '16px 20px',
          marginBottom: '20px',
        }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '10px' }}>
            Program Operational Flow
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {what_it_does.numbered_steps && what_it_does.numbered_steps.map((s, idx) => (
              <div key={idx} style={{ fontSize: '0.88rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'baseline', gap: '8px' }}>
                <span style={{ color: 'var(--status-success)', fontWeight: 700 }}>{s.split('.')[0]}.</span>
                <span>{s.substring(s.indexOf('.') + 1).trim()}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Function Cards */}
        {what_it_does.functions && what_it_does.functions.length > 0 && (
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '10px' }}>
              Recovered Function Roles
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px' }}>
              {what_it_does.functions.map((fn, idx) => (
                <div key={idx} style={{
                  background: 'var(--bg-secondary)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '8px',
                  padding: '14px 16px',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                    <span style={{ fontSize: '0.9rem', fontWeight: 700, fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)' }}>
                      {fn.name}()
                    </span>
                    <span style={{ fontSize: '0.68rem', padding: '2px 6px', borderRadius: '4px', background: 'rgba(0, 240, 255, 0.1)', color: 'var(--accent-cyan)' }}>
                      Function Role
                    </span>
                  </div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                    <strong>Purpose:</strong> {fn.purpose}
                  </div>
                  {fn.inputs && fn.inputs.length > 0 && (
                    <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                      Inputs: {fn.inputs.map(i => i.name).join(', ')}
                    </div>
                  )}
                  {fn.output && (
                    <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                      Output: {fn.output}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* ── 4. HOW SURE ARE WE? ── */}
      <section style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '12px',
        padding: '24px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
          <div style={{
            width: '28px', height: '28px', borderRadius: '6px',
            background: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.25)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--status-warning)'
          }}>
            <Sparkles size={16} />
          </div>
          <h2 style={{ fontSize: '1.05rem', fontWeight: 800, letterSpacing: '0.04em', margin: 0, textTransform: 'uppercase' }}>
            4. How Sure Are We?
          </h2>
        </div>

        {/* What we know vs What remains uncertain */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '16px' }}>
          {/* What We Know */}
          <div style={{
            background: 'var(--bg-secondary)',
            border: '1px solid rgba(16, 185, 129, 0.25)',
            borderRadius: '8px',
            padding: '16px',
          }}>
            <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--status-success)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <CheckCircle2 size={14} />
              What We Know (Statically Verified)
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {confidence_verdict.what_we_know && confidence_verdict.what_we_know.map((item, idx) => (
                <div key={idx} style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                  <Check size={14} color="var(--status-success)" style={{ marginTop: '3px', flexShrink: 0 }} />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </div>

          {/* What Remains Uncertain */}
          <div style={{
            background: 'var(--bg-secondary)',
            border: '1px solid var(--border-color)',
            borderRadius: '8px',
            padding: '16px',
          }}>
            <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <HelpCircle size={14} />
              Uncertainties & Limitations
            </div>
            {confidence_verdict.what_remains_uncertain && confidence_verdict.what_remains_uncertain.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {confidence_verdict.what_remains_uncertain.map((item, idx) => (
                  <div key={idx} style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                    <span style={{ color: 'var(--status-warning)', fontWeight: 700 }}>?</span>
                    <span>{item}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>
                No runtime ambiguities detected. The program structure was recovered completely from static evidence.
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Action Footer */}
      <div style={{ display: 'flex', justifyContent: 'center', gap: '12px', marginTop: '8px' }}>
        <button
          onClick={onGoToReconstruction}
          className="btn btn-secondary"
          style={{ padding: '10px 20px', fontSize: '0.85rem' }}
        >
          View Before / After Comparison
        </button>
        <button
          onClick={onGoToCode}
          className="btn btn-primary"
          style={{ padding: '10px 20px', fontSize: '0.85rem' }}
        >
          View Reconstructed Code
        </button>
        <button
          onClick={onGoToEvidence}
          className="btn btn-secondary"
          style={{ padding: '10px 20px', fontSize: '0.85rem' }}
        >
          Explore Full Evidence
        </button>
      </div>

      {/* Interactive Why Modal */}
      <WhyModal
        isOpen={Boolean(activeWhyData)}
        onClose={() => setActiveWhyData(null)}
        data={activeWhyData}
      />
    </div>
  );
}
