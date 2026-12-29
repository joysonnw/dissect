import React, { useState, useEffect, useRef } from 'react';
import { Upload, Play, RefreshCw, Code, AlertCircle, FileCode, HardDrive } from 'lucide-react';
import { analyzeCode, PRESET_SAMPLES } from '../services/api';

export default function Analyze({ initialSample, onAnalysisStart }) {
  const [inputMethod, setInputMethod] = useState('paste'); // 'paste' | 'upload'
  const [sourceCode, setSourceCode]   = useState('');
  const [filename, setFilename]       = useState('input.py');
  const [fileInfo, setFileInfo]       = useState(null);
  const [analyzing, setAnalyzing]     = useState(false);
  const [error, setError]             = useState(null);

  const fileInputRef = useRef(null);

  useEffect(() => {
    if (initialSample) {
      const code = initialSample.obfuscated_code || initialSample.code || '';
      setSourceCode(code);
      setFilename(initialSample.name ? `${initialSample.name}.py` : 'sample.py');
      setInputMethod('paste');
    }
  }, [initialSample]);

  const loadExample = (key) => {
    const s = PRESET_SAMPLES[key];
    if (!s) return;
    setSourceCode(s.code);
    setFilename(`${key}.py`);
    setFileInfo(null);
    setInputMethod('paste');
    setError(null);
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    setSourceCode(text);
    setFilename(file.name);
    setFileInfo({
      name: file.name,
      size: `${(file.size / 1024).toFixed(1)} KB`,
    });
    setInputMethod('upload');
    setError(null);
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (!file) return;
    const fakeEvent = { target: { files: [file] } };
    await handleFileUpload(fakeEvent);
  };

  const runAnalysis = async () => {
    if (!sourceCode.trim()) {
      setError('Please paste or upload Python code before running analysis.');
      return;
    }
    setError(null);
    setAnalyzing(true);
    try {
      const res = await analyzeCode({
        source_code: sourceCode,
        filename: filename,
        use_structural_prompt: true,
        temperature: 0.0,
        num_beams: 3,
      });
      const analysisId = res.result?.analysis_id || res.analysis_id;
      const taskId     = res.task_id;
      onAnalysisStart(analysisId, taskId, sourceCode);
    } catch (err) {
      setError(err.message || 'Analysis could not be completed. Please check your code.');
      setAnalyzing(false);
    }
  };

  return (
    <div style={{ height: '100%', overflowY: 'auto', padding: '40px 24px' }}>
      <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
        
        {/* Header */}
        <div>
          <h1 style={{ fontSize: '1.8rem', fontWeight: 900, letterSpacing: '-0.03em', marginBottom: '6px' }}>
            Analyze Python
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem', margin: 0 }}>
            Paste obfuscated Python code or upload a file.
          </p>
        </div>

        {/* Input Card */}
        <div style={{
          background: 'var(--bg-card)',
          border: '1px solid var(--border-color)',
          borderRadius: '12px',
          padding: '20px',
          display: 'flex',
          flexDirection: 'column',
          gap: '16px',
        }}>
          {/* Method Toggle */}
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={() => setInputMethod('paste')}
              className={inputMethod === 'paste' ? 'btn btn-primary' : 'btn btn-secondary'}
              style={{ padding: '7px 16px', fontSize: '0.82rem', gap: '6px' }}
            >
              <Code size={14} />
              Paste Code
            </button>
            <button
              onClick={() => setInputMethod('upload')}
              className={inputMethod === 'upload' ? 'btn btn-primary' : 'btn btn-secondary'}
              style={{ padding: '7px 16px', fontSize: '0.82rem', gap: '6px' }}
            >
              <Upload size={14} />
              Upload File
            </button>
          </div>

          {/* Textarea or Dropzone */}
          {inputMethod === 'paste' ? (
            <div>
              <textarea
                value={sourceCode}
                onChange={e => { setSourceCode(e.target.value); setError(null); }}
                className="code-editor-area"
                placeholder="# Paste obfuscated Python here..."
                style={{ width: '100%', height: '260px', resize: 'vertical' }}
              />
            </div>
          ) : (
            <div
              onDrop={handleDrop}
              onDragOver={e => e.preventDefault()}
              style={{
                border: '2px dashed var(--border-color)',
                borderRadius: '10px',
                padding: '44px 24px',
                textAlign: 'center',
                cursor: 'pointer',
                background: 'var(--bg-secondary)',
              }}
              onClick={() => fileInputRef.current?.click()}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".py"
                onChange={handleFileUpload}
                style={{ display: 'none' }}
              />
              <Upload size={32} color="var(--accent-cyan)" style={{ marginBottom: '10px' }} />
              <p style={{ fontWeight: 700, marginBottom: '4px', fontSize: '0.92rem' }}>Drop a .py file here or click to browse</p>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', margin: 0 }}>Accepts standard Python files</p>
            </div>
          )}

          {/* Uploaded File Info */}
          {fileInfo && (
            <div style={{
              padding: '10px 14px',
              background: 'var(--bg-secondary)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              display: 'flex',
              gap: '16px',
              fontSize: '0.8rem',
            }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                <FileCode size={13} color="var(--accent-cyan)" />
                {fileInfo.name}
              </span>
              <span style={{ color: 'var(--text-muted)' }}>{fileInfo.size}</span>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div style={{
              padding: '12px 14px',
              background: 'var(--status-error-bg)',
              border: '1px solid rgba(239,68,68,0.3)',
              borderRadius: '8px',
              color: 'var(--status-error)',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              fontSize: '0.84rem'
            }}>
              <AlertCircle size={15} />
              {error}
            </div>
          )}
        </div>

        {/* Primary Action Button */}
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
          <button
            onClick={runAnalysis}
            disabled={analyzing}
            className="btn btn-primary pulse-active"
            style={{
              width: '100%',
              padding: '14px',
              fontSize: '1rem',
              fontWeight: 800,
              borderRadius: '8px',
              gap: '8px',
            }}
          >
            {analyzing ? (
              <>
                <RefreshCw size={17} style={{ animation: 'spin 1.2s linear infinite' }} />
                Analyzing…
              </>
            ) : (
              <>
                <Play size={17} />
                Analyze Code
              </>
            )}
          </button>

          {/* Example Links */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', justifyContent: 'center' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              Try an example:
            </span>
            <button
              onClick={() => loadExample('xor_generator_payload')}
              style={{
                background: 'transparent', border: 'none', color: 'var(--accent-cyan)',
                fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer', padding: '0 4px',
                textDecoration: 'underline', textUnderlineOffset: '3px'
              }}
            >
              XOR Payload
            </button>
            <span style={{ color: 'var(--border-color)' }}>•</span>
            <button
              onClick={() => loadExample('nested_exec_payload')}
              style={{
                background: 'transparent', border: 'none', color: 'var(--accent-cyan)',
                fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer', padding: '0 4px',
                textDecoration: 'underline', textUnderlineOffset: '3px'
              }}
            >
              Nested exec
            </button>
            <span style={{ color: 'var(--border-color)' }}>•</span>
            <button
              onClick={() => loadExample('token_encoded')}
              style={{
                background: 'transparent', border: 'none', color: 'var(--accent-cyan)',
                fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer', padding: '0 4px',
                textDecoration: 'underline', textUnderlineOffset: '3px'
              }}
            >
              Base64
            </button>
          </div>

          <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
            Static analysis only • No code execution
          </span>
        </div>

      </div>
    </div>
  );
}
