import React, { useState, useEffect } from 'react';
import { X, Moon, Sun, Settings, Shield, Lock, Cpu, Check, AlertCircle } from 'lucide-react';
import { getLLMConfig, updateLLMConfig } from '../services/api';

export default function SettingsModal({ isOpen, onClose, theme, onToggleTheme }) {
  const [llmConfig, setLlmConfig] = useState(null);
  const [externalEnabled, setExternalEnabled] = useState(false);
  const [provider, setProvider] = useState('none');
  const [saving, setSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (isOpen) {
      getLLMConfig()
        .then(data => {
          setLlmConfig(data);
          setExternalEnabled(data.external_enabled || false);
          setProvider(data.provider || 'none');
          setError(null);
        })
        .catch(err => {
          setError(err.message);
        });
    }
  }, [isOpen]);

  const handleSavePrivacy = async () => {
    setSaving(true);
    setError(null);
    try {
      await updateLLMConfig({
        external_enabled: externalEnabled,
        provider: externalEnabled ? provider : 'none',
      });
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 2000);
    } catch (err) {
      setError(err.message || 'Failed to update LLM configuration');
    } finally {
      setSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      zIndex: 1000,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(6px)',
      padding: '20px',
    }}>
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '14px',
        width: '100%',
        maxWidth: '520px',
        boxShadow: '0 20px 50px rgba(0, 0, 0, 0.5), 0 0 30px rgba(0, 240, 255, 0.1)',
        overflow: 'hidden',
        animation: 'scaleIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
      }}>
        {/* Header */}
        <div style={{
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--bg-secondary)',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Settings size={18} color="var(--accent-cyan)" />
            <h3 style={{ fontSize: '1rem', fontWeight: 800, margin: 0 }}>
              System & Privacy Settings
            </h3>
          </div>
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

        {/* Body */}
        <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '20px', maxHeight: '70vh', overflowY: 'auto' }}>
          
          {/* Appearance Theme */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div>
              <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '2px' }}>
                Interface Theme
              </div>
              <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                Switch between dark and light appearance
              </div>
            </div>
            <button
              onClick={onToggleTheme}
              className="btn btn-secondary"
              style={{ padding: '6px 14px', fontSize: '0.8rem', gap: '6px' }}
            >
              {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
              {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
            </button>
          </div>

          <div style={{ height: '1px', background: 'var(--border-color)' }} />

          {/* AI / LLM Privacy Configuration */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Cpu size={16} color="var(--accent-cyan)" />
              <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                AI Semantic Explanation Privacy
              </div>
            </div>

            {error && (
              <div style={{
                background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)',
                borderRadius: '6px', padding: '8px 12px', fontSize: '0.78rem', color: 'var(--status-error)'
              }}>
                {error}
              </div>
            )}

            {/* External LLM Consent Toggle */}
            <div style={{
              background: 'var(--bg-secondary)', border: '1px solid var(--border-color)',
              borderRadius: '8px', padding: '14px', display: 'flex', flexDirection: 'column', gap: '10px'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    External LLM Processing
                  </div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                    {externalEnabled ? "Enabled (Subject to provider data policy)" : "Disabled (Strict Local-Only Mode)"}
                  </div>
                </div>

                <button
                  onClick={() => setExternalEnabled(!externalEnabled)}
                  className={externalEnabled ? "btn btn-primary" : "btn btn-secondary"}
                  style={{ padding: '5px 12px', fontSize: '0.78rem' }}
                >
                  {externalEnabled ? "Authorized" : "Disabled (Local)"}
                </button>
              </div>

              {/* Provider Selection */}
              {externalEnabled && (
                <div style={{ marginTop: '6px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <label style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
                    Select AI Provider:
                  </label>
                  <select
                    value={provider}
                    onChange={e => setProvider(e.target.value)}
                    style={{
                      padding: '7px 10px', borderRadius: '6px', border: '1px solid var(--border-color)',
                      background: 'var(--bg-card)', color: 'var(--text-primary)', fontSize: '0.8rem',
                      fontFamily: 'inherit'
                    }}
                  >
                    <option value="gemini">Google Gemini API (via GEMINI_API_KEY)</option>
                    <option value="ollama">Ollama Local Model (http://localhost:11434)</option>
                    <option value="openai_compatible">OpenAI-Compatible Endpoint</option>
                  </select>
                </div>
              )}

              {/* Privacy Disclosures */}
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', lineHeight: 1.4, marginTop: '4px' }}>
                <strong style={{ color: 'var(--text-secondary)' }}>Privacy Safeguards:</strong> DISSECT never sends raw source code blindly. Secret screening automatically redacts passwords, tokens, and API keys before any prompt is assembled. Full files are never transmitted; only structured forensic findings and bounded excerpts are processed.
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '6px' }}>
                <button
                  onClick={handleSavePrivacy}
                  disabled={saving}
                  className="btn btn-secondary"
                  style={{ padding: '5px 14px', fontSize: '0.76rem', gap: '4px' }}
                >
                  {savedSuccess ? <Check size={12} color="var(--status-success)" /> : null}
                  {savedSuccess ? "Saved!" : saving ? "Saving..." : "Save Privacy Settings"}
                </button>
              </div>
            </div>
          </div>

          <div style={{ height: '1px', background: 'var(--border-color)' }} />

          {/* Static Safety Notice */}
          <div style={{
            background: 'var(--bg-secondary)',
            border: '1px solid var(--border-color)',
            borderRadius: '8px',
            padding: '14px',
            fontSize: '0.76rem',
            color: 'var(--text-secondary)',
            lineHeight: 1.5,
          }}>
            <strong style={{ color: 'var(--status-success)' }}>● Safe Static Execution Guarantee:</strong> All deobfuscation operates purely via static AST reduction and mathematical folding. Submitted and discovered programs are never dynamically executed.
          </div>
        </div>

        {/* Footer */}
        <div style={{
          padding: '12px 20px',
          borderTop: '1px solid var(--border-color)',
          background: 'var(--bg-secondary)',
          display: 'flex',
          justifyContent: 'flex-end',
        }}>
          <button
            onClick={onClose}
            className="btn btn-primary"
            style={{ padding: '6px 18px', fontSize: '0.82rem' }}
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
