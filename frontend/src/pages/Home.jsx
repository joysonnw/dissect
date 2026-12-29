import React from 'react';
import { ArrowRight, Terminal } from 'lucide-react';
import { PRESET_SAMPLES } from '../services/api';

export default function Home({ onAnalyze, onTrySample }) {
  return (
    <div style={{ height: '100%', overflowY: 'auto', display: 'flex', flexDirection: 'column' }}>
      
      {/* ── Hero Section ── */}
      <section style={{
        flex: 1,
        minHeight: '65vh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '60px 24px 40px',
        textAlign: 'center',
        position: 'relative',
      }}>
        {/* Subtle background glow */}
        <div style={{
          position: 'absolute', top: '25%', left: '50%', transform: 'translateX(-50%)',
          width: '500px', height: '240px',
          background: 'radial-gradient(ellipse, rgba(0,240,255,0.06) 0%, transparent 70%)',
          pointerEvents: 'none',
        }} />

        <h1 style={{
          fontSize: 'clamp(3.2rem, 7vw, 5.5rem)',
          fontWeight: 900,
          letterSpacing: '-0.04em',
          fontFamily: 'var(--font-display)',
          lineHeight: 1.05,
          marginBottom: '12px',
          background: 'linear-gradient(135deg, #ffffff 0%, var(--accent-cyan) 65%, #a855f7 100%)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          backgroundClip: 'text',
        }}>
          DISSECT
        </h1>

        <p style={{
          fontSize: 'clamp(1.15rem, 2.5vw, 1.5rem)',
          fontWeight: 700,
          color: 'var(--text-primary)',
          marginBottom: '12px',
          fontFamily: 'var(--font-display)',
        }}>
          Understand hidden Python code.
        </p>

        <p style={{
          fontSize: '0.95rem',
          color: 'var(--text-secondary)',
          maxWidth: '560px',
          lineHeight: 1.6,
          marginBottom: '36px',
        }}>
          Analyze obfuscated Python, reconstruct hidden code, and explain what it does without executing it.
        </p>

        {/* Primary CTA */}
        <button
          onClick={onAnalyze}
          className="btn btn-primary pulse-active"
          style={{
            padding: '14px 36px',
            fontSize: '1.05rem',
            fontWeight: 800,
            borderRadius: '10px',
            gap: '10px',
            boxShadow: '0 4px 20px rgba(0, 240, 255, 0.25)',
            marginBottom: '24px',
          }}
        >
          <Terminal size={18} />
          Analyze Code
          <ArrowRight size={16} />
        </button>

        {/* Try an Example Links */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', justifyContent: 'center' }}>
          <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            Try an example:
          </span>
          <button
            onClick={() => onTrySample(PRESET_SAMPLES.xor_generator_payload)}
            style={{
              background: 'transparent', border: 'none', color: 'var(--accent-cyan)',
              fontSize: '0.82rem', fontWeight: 600, cursor: 'pointer', padding: '2px 6px',
              textDecoration: 'underline', textUnderlineOffset: '3px'
            }}
          >
            XOR Payload
          </button>
          <span style={{ color: 'var(--border-color)' }}>•</span>
          <button
            onClick={() => onTrySample(PRESET_SAMPLES.nested_exec_payload)}
            style={{
              background: 'transparent', border: 'none', color: 'var(--accent-cyan)',
              fontSize: '0.82rem', fontWeight: 600, cursor: 'pointer', padding: '2px 6px',
              textDecoration: 'underline', textUnderlineOffset: '3px'
            }}
          >
            Nested exec
          </button>
          <span style={{ color: 'var(--border-color)' }}>•</span>
          <button
            onClick={() => onTrySample(PRESET_SAMPLES.token_encoded)}
            style={{
              background: 'transparent', border: 'none', color: 'var(--accent-cyan)',
              fontSize: '0.82rem', fontWeight: 600, cursor: 'pointer', padding: '2px 6px',
              textDecoration: 'underline', textUnderlineOffset: '3px'
            }}
          >
            Base64
          </button>
        </div>
      </section>

      {/* ── How It Works (Minimal 3-Step) ── */}
      <section style={{
        padding: '48px 24px',
        borderTop: '1px solid var(--border-color)',
        background: 'var(--bg-secondary)',
      }}>
        <div style={{ maxWidth: '800px', margin: '0 auto', textAlign: 'center' }}>
          <h2 style={{
            fontSize: '0.75rem',
            fontWeight: 800,
            color: 'var(--text-muted)',
            letterSpacing: '0.1em',
            textTransform: 'uppercase',
            marginBottom: '32px',
          }}>
            How It Works
          </h2>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            gap: '24px',
            textAlign: 'left',
          }}>
            <div>
              <div style={{ fontSize: '0.92rem', fontWeight: 800, color: 'var(--accent-cyan)', marginBottom: '6px' }}>
                1. Decode
              </div>
              <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                Safely extracts hidden strings, byte arrays, and encoded constant expressions using abstract static evaluation.
              </p>
            </div>

            <div>
              <div style={{ fontSize: '0.92rem', fontWeight: 800, color: '#c084fc', marginBottom: '6px' }}>
                2. Reconstruct
              </div>
              <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                Eliminates exec/eval wrappers, simplifies control flow, and synthesizes clean, valid Python AST.
              </p>
            </div>

            <div>
              <div style={{ fontSize: '0.92rem', fontWeight: 800, color: 'var(--status-success)', marginBottom: '6px' }}>
                3. Explain
              </div>
              <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                Explains the program's purpose and operations in simple language with verifiable static evidence.
              </p>
            </div>
          </div>
        </div>
      </section>

    </div>
  );
}
