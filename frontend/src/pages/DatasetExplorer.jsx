import React, { useState, useEffect } from 'react';
import { 
  Database, Search, Filter, Layers, CheckCircle2, Shield, 
  ExternalLink, Code, FileText, ArrowRight, X, Sparkles, Terminal
} from 'lucide-react';
import { getDatasetStatistics, getDatasetSamples } from '../services/api';

export default function DatasetExplorer({ onSelectSampleForAnalysis }) {
  const [samples, setSamples] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSplit, setSelectedSplit] = useState('all');
  const [selectedType, setSelectedType] = useState('all');
  const [activeSample, setActiveSample] = useState(null);

  // Fallback initial dataset in case API is loading or offline
  const fallbackSamples = [
    {
      sample_id: "P001_ast_mangled",
      program_id: "P001",
      name: "Fibonacci Sequence Generator",
      domain: "math_numeric",
      split: "train",
      obfuscation_type: "ast_mangled",
      loc: 16,
      cyclomatic_complexity: 3,
      entropy: 4.85,
      obfuscated_code: `if False:\n    'opaque_predicate_bogus_branch'\n\ndef _0x7b2a(_0x9f1c: int) -> list:\n    if _0x9f1c <= 0:\n        return []\n    elif _0x9f1c == 1:\n        return [0]\n    _0x4d8e = [0, 1]\n    for _0x1a2b in range(2, _0x9f1c):\n        _0x4d8e.append(_0x4d8e[-1] + _0x4d8e[-2])\n    return _0x4d8e\n\n_0x3c5f = _0x7b2a(10)\nprint('Computed sequence:', _0x3c5f)\n`,
      reference_code: `def fibonacci_sequence(n: int) -> list:\n    if n <= 0:\n        return []\n    elif n == 1:\n        return [0]\n    seq = [0, 1]\n    for _ in range(2, n):\n        seq.append(seq[-1] + seq[-2])\n    return seq\n\nresult = fibonacci_sequence(10)\nprint("Computed sequence:", result)\n`
    },
    {
      sample_id: "P007_control_flow_flattened",
      program_id: "P007",
      name: "Iterative Factorial Computation",
      domain: "math_numeric",
      split: "train",
      obfuscation_type: "control_flow_flattened",
      loc: 14,
      cyclomatic_complexity: 5,
      entropy: 5.12,
      obfuscated_code: `# [DISSECT: Custom Control-Flow Flattening Obfuscation]\nimport base64\n_dispatcher_state = 10\n_state_table = {\n    10: b'def factorial_iterative(n: int) -> int:',\n    20: b'    res = 1',\n    30: b'    for i in range(2, n + 1):',\n    40: b'        res *= i',\n    50: b'    return res',\n    60: b'print(factorial_iterative(6))',\n}\nwhile _dispatcher_state in _state_table:\n    _next_op = base64.b64decode(_state_table[_dispatcher_state]).decode()\n    exec(_next_op, globals())\n    _dispatcher_state += 10\n`,
      reference_code: `def factorial_iterative(n: int) -> int:\n    res = 1\n    for i in range(2, n + 1):\n        res *= i\n    return res\nprint(factorial_iterative(6))\n`
    },
    {
      sample_id: "P051_token_encoded",
      program_id: "P051",
      name: "URL Component Parser",
      domain: "network_web",
      split: "train",
      obfuscation_type: "token_encoded",
      loc: 7,
      cyclomatic_complexity: 2,
      entropy: 5.62,
      obfuscated_code: `import base64\ndef parse_url_components(url):\n    proto, _, rest = url.partition(__import__('base64').b64decode(b'Oi8v').decode())\n    host, _, path = rest.partition(__import__('base64').b64decode(b'Lw==').decode())\n    return {__import__('base64').b64decode(b'cHJvdG9jb2w=').decode(): proto, __import__('base64').b64decode(b'aG9zdA==').decode(): host, __import__('base64').b64decode(b'cGF0aA==').decode(): '/' + path}\nprint(parse_url_components('https://api.dissect-research.org/v1/analyze'))\n`,
      reference_code: `def parse_url_components(url):\n    proto, _, rest = url.partition('://')\n    host, _, path = rest.partition('/')\n    return {'protocol': proto, 'host': host, 'path': '/' + path}\nprint(parse_url_components('https://api.dissect-research.org/v1/analyze'))\n`
    },
    {
      sample_id: "P061_pyarmor_simulation",
      program_id: "P061",
      name: "Cryptographic SHA256 Digester",
      domain: "cryptography",
      split: "train",
      obfuscation_type: "pyarmor_simulation",
      loc: 13,
      cyclomatic_complexity: 2,
      entropy: 5.84,
      obfuscated_code: `# -*- coding: utf-8 -*-\n# Protected by PyArmor (Simulation Engine v1.0.0)\n__pyarmor__(__name__, __file__, b'aW1wb3J0IGhhc2hsaWIKZGVmIGNvbXB1dGVfc2hh...')\n\nimport base64 as _pyarmor_b64\n_pyarmor_runtime_blob = b"""aW1wb3J0IGhhc2hsaWIKZGVmIGNvbXB1dGVfc2hhMjU2X2RpZ2VzdChwYXlsb2FkOiBzdHIpIC0+IHN0cjoKICAgIHJldHVybiBoYXNobGliLnNoYTI1NihwYXlsb2FkLmVuY29kZSgndXRmLTgnKSkuaGV4ZGlnZXN0KCkKcHJpbnQoY29tcHV0ZV9zaGEyNTZfZGlnZXN0KCdTdGF0aWNEZW9iZnVzY2F0aW9uUmVzZWFyY2hCZW5jaG1hcmsnKSkK"""\n\ndef _pyarmor_bootstrap():\n    _raw_bytes = _pyarmor_b64.b64decode(_pyarmor_runtime_blob)\n    return compile(_raw_bytes.decode('utf-8'), '<dissect_pyarmor_virtual>', 'exec')\n\nexec(_pyarmor_bootstrap(), globals())\n`,
      reference_code: `import hashlib\ndef compute_sha256_digest(payload: str) -> str:\n    return hashlib.sha256(payload.encode('utf-8')).hexdigest()\nprint(compute_sha256_digest('StaticDeobfuscationResearchBenchmark'))\n`
    },
    {
      sample_id: "P086_ast_mangled",
      program_id: "P086",
      name: "Asynchronous Worker Queue Task",
      domain: "concurrency_async",
      split: "test",
      obfuscation_type: "ast_mangled",
      loc: 18,
      cyclomatic_complexity: 4,
      entropy: 4.92,
      obfuscated_code: `def _0xa19c(_0xfe21: list) -> dict:\n    _0xbb32 = {}\n    for _0x77aa in _0xfe21:\n        _0xbb32[_0x77aa] = len(str(_0x77aa))\n    return _0xbb32\nprint(_0xa19c(['task_1', 'task_2', 'worker_batch']))\n`,
      reference_code: `def process_task_batch(tasks: list) -> dict:\n    summary = {}\n    for task in tasks:\n        summary[task] = len(str(task))\n    return summary\nprint(process_task_batch(['task_1', 'task_2', 'worker_batch']))\n`
    }
  ];

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [statsRes, samplesRes] = await Promise.allSettled([
        getDatasetStatistics(),
        getDatasetSamples(100)
      ]);

      if (statsRes.status === 'fulfilled' && statsRes.value) {
        setStats(statsRes.value);
      }
      if (samplesRes.status === 'fulfilled' && samplesRes.value && samplesRes.value.length > 0) {
        setSamples(samplesRes.value);
      } else {
        setSamples(fallbackSamples);
      }
    } catch {
      setSamples(fallbackSamples);
    } finally {
      setLoading(false);
    }
  };

  const filteredSamples = samples.filter(s => {
    const matchesSearch = 
      (s.name && s.name.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (s.program_id && s.program_id.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (s.sample_id && s.sample_id.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (s.domain && s.domain.toLowerCase().includes(searchQuery.toLowerCase()));

    const matchesSplit = selectedSplit === 'all' || s.split === selectedSplit;
    const matchesType = selectedType === 'all' || s.obfuscation_type === selectedType;

    return matchesSearch && matchesSplit && matchesType;
  });

  const getSplitBadgeColor = (split) => {
    if (split === 'train') return { bg: 'rgba(0, 240, 255, 0.1)', border: 'var(--accent-cyan)', text: 'var(--accent-cyan)' };
    if (split === 'validation') return { bg: 'rgba(168, 85, 247, 0.1)', border: 'var(--accent-purple)', text: 'var(--accent-purple)' };
    return { bg: 'rgba(34, 197, 94, 0.1)', border: 'var(--accent-green)', text: 'var(--accent-green)' };
  };

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '36px 48px', maxWidth: '1400px', margin: '0 auto', width: '100%' }}>
      {/* Header */}
      <div style={{ marginBottom: '32px' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '4px 10px', background: 'var(--accent-cyan-dim)', border: '1px solid var(--accent-cyan-glow)', borderRadius: '16px', marginBottom: '12px' }}>
          <Database size={14} color="var(--accent-cyan)" />
          <span style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: '0.06em', color: 'var(--accent-cyan)', textTransform: 'uppercase' }}>
            Zero-Leakage Program Benchmark
          </span>
        </div>
        <h1 style={{ fontSize: '2.2rem', fontWeight: 800, margin: '0 0 8px', letterSpacing: '-0.02em' }}>
          Dataset Explorer
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem', margin: 0, maxWidth: '800px' }}>
          Explore the curated corpus of 100 functional base Python programs across 10 engineering domains and 400 obfuscated variants partitioned with strict Program-ID zero data leakage.
        </p>
      </div>

      {/* Dataset Statistics Bar */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '32px' }}>
        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '16px 20px' }}>
          <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600, marginBottom: '4px' }}>
            Total Base Programs
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>
            100
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            P001–P100 (10 Technical Domains)
          </div>
        </div>

        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '16px 20px' }}>
          <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600, marginBottom: '4px' }}>
            Total Obfuscated Samples
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)' }}>
            400
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            4 distinct transformation engines
          </div>
        </div>

        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '16px 20px' }}>
          <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600, marginBottom: '4px' }}>
            Split Partitioning
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--accent-purple)', fontFamily: 'var(--font-mono)' }}>
            70 / 15 / 15
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            Train: 280 &bull; Val: 60 &bull; Test: 60
          </div>
        </div>

        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '16px 20px' }}>
          <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600, marginBottom: '4px' }}>
            Data Leakage Overlap
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--accent-green)', fontFamily: 'var(--font-mono)' }}>
            0.0%
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--accent-green)', marginTop: '4px', display: 'flex', alignItems: 'center', gap: '4px' }}>
            <CheckCircle2 size={12} />
            Strict Program ID Isolation
          </div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '8px',
        padding: '16px 20px',
        display: 'flex',
        gap: '16px',
        alignItems: 'center',
        flexWrap: 'wrap',
        marginBottom: '24px'
      }}>
        <div style={{ flex: 1, minWidth: '240px', position: 'relative' }}>
          <Search size={16} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
          <input
            type="text"
            placeholder="Search programs by name, ID, or domain..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              width: '100%',
              background: 'var(--bg-dark)',
              border: '1px solid var(--border-color)',
              color: 'var(--text-primary)',
              borderRadius: '6px',
              padding: '8px 12px 8px 36px',
              fontSize: '0.85rem'
            }}
          />
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Filter size={15} color="var(--text-muted)" />
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Split:</span>
          <select
            value={selectedSplit}
            onChange={(e) => setSelectedSplit(e.target.value)}
            style={{
              background: 'var(--bg-dark)',
              color: 'var(--text-primary)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              padding: '6px 12px',
              fontSize: '0.82rem'
            }}
          >
            <option value="all">All Splits</option>
            <option value="train">Train (P001–P070)</option>
            <option value="validation">Validation (P071–P085)</option>
            <option value="test">Test (P086–P100)</option>
          </select>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Layers size={15} color="var(--text-muted)" />
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 600 }}>Obfuscation:</span>
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            style={{
              background: 'var(--bg-dark)',
              color: 'var(--text-primary)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              padding: '6px 12px',
              fontSize: '0.82rem'
            }}
          >
            <option value="all">All Types</option>
            <option value="ast_mangled">AST Identifier Mangling</option>
            <option value="token_encoded">Token Minification &amp; Base64</option>
            <option value="control_flow_flattened">Control-Flow Flattening</option>
            <option value="pyarmor_simulation">PyArmor Simulation</option>
          </select>
        </div>
      </div>

      {/* Samples Table */}
      <div style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: '8px',
        overflow: 'hidden'
      }}>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.86rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border-color)', background: 'var(--bg-dark)' }}>
                <th style={{ padding: '12px 18px', fontWeight: 700, color: 'var(--text-secondary)' }}>Sample ID</th>
                <th style={{ padding: '12px 18px', fontWeight: 700, color: 'var(--text-secondary)' }}>Program Name</th>
                <th style={{ padding: '12px 16px', fontWeight: 700, color: 'var(--text-secondary)' }}>Domain</th>
                <th style={{ padding: '12px 14px', fontWeight: 700, color: 'var(--text-secondary)' }}>Split</th>
                <th style={{ padding: '12px 16px', fontWeight: 700, color: 'var(--text-secondary)' }}>Obfuscation Engine</th>
                <th style={{ padding: '12px 14px', fontWeight: 700, color: 'var(--text-secondary)' }}>Entropy</th>
                <th style={{ padding: '12px 18px', fontWeight: 700, color: 'var(--text-secondary)', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredSamples.map((sample, idx) => {
                const splitBadge = getSplitBadgeColor(sample.split);
                return (
                  <tr 
                    key={idx}
                    style={{
                      borderBottom: '1px solid var(--border-subtle)',
                      transition: 'background 0.2s',
                      cursor: 'pointer'
                    }}
                    onClick={() => setActiveSample(sample)}
                  >
                    <td style={{ padding: '14px 18px', fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--accent-cyan)' }}>
                      {sample.sample_id}
                    </td>
                    <td style={{ padding: '14px 18px', fontWeight: 600 }}>
                      {sample.name || sample.program_id}
                    </td>
                    <td style={{ padding: '14px 16px', color: 'var(--text-secondary)' }}>
                      <span style={{ padding: '2px 8px', background: 'var(--bg-dark)', borderRadius: '4px', border: '1px solid var(--border-color)', fontSize: '0.75rem' }}>
                        {sample.domain || 'general'}
                      </span>
                    </td>
                    <td style={{ padding: '14px 14px' }}>
                      <span style={{
                        padding: '2px 8px',
                        borderRadius: '4px',
                        fontSize: '0.72rem',
                        fontWeight: 700,
                        textTransform: 'uppercase',
                        background: splitBadge.bg,
                        border: `1px solid ${splitBadge.border}`,
                        color: splitBadge.text
                      }}>
                        {sample.split}
                      </span>
                    </td>
                    <td style={{ padding: '14px 16px', color: 'var(--text-primary)' }}>
                      {sample.obfuscation_type}
                    </td>
                    <td style={{ padding: '14px 14px', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)' }}>
                      {sample.entropy?.toFixed(2) || '—'}
                    </td>
                    <td style={{ padding: '14px 18px', textAlign: 'right' }}>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          if (onSelectSampleForAnalysis) {
                            onSelectSampleForAnalysis(sample);
                          }
                        }}
                        className="btn btn-secondary"
                        style={{ padding: '4px 10px', fontSize: '0.75rem', gap: '4px' }}
                      >
                        Inspect
                        <ArrowRight size={12} />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Code Inspector Drawer / Modal */}
      {activeSample && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0,0,0,0.65)',
          backdropFilter: 'blur(4px)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 100,
          padding: '24px'
        }}>
          <div style={{
            background: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            borderRadius: '10px',
            width: '100%',
            maxWidth: '1050px',
            maxHeight: '90vh',
            display: 'flex',
            flexDirection: 'column',
            boxShadow: '0 20px 40px rgba(0,0,0,0.5)'
          }}>
            {/* Modal Header */}
            <div style={{
              padding: '18px 24px',
              borderBottom: '1px solid var(--border-color)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: 'var(--bg-panel)'
            }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0 }}>
                    {activeSample.name}
                  </h2>
                  <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--accent-cyan)' }}>
                    [{activeSample.sample_id}]
                  </span>
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  Domain: {activeSample.domain} &bull; Split: {activeSample.split} &bull; Engine: {activeSample.obfuscation_type}
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <button
                  onClick={() => {
                    if (onSelectSampleForAnalysis) {
                      onSelectSampleForAnalysis(activeSample);
                    }
                  }}
                  className="btn btn-primary"
                  style={{ padding: '6px 14px', fontSize: '0.82rem' }}
                >
                  <Sparkles size={14} />
                  Analyze in Workstation
                </button>
                <button
                  onClick={() => setActiveSample(null)}
                  style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', padding: '4px' }}
                >
                  <X size={20} />
                </button>
              </div>
            </div>

            {/* Modal Body: Side-by-side comparison */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', flex: 1, overflow: 'hidden' }}>
              <div style={{ borderRight: '1px solid var(--border-color)', display: 'flex', flexDirection: 'column' }}>
                <div style={{ padding: '10px 16px', background: 'var(--bg-dark)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.78rem', fontWeight: 600, color: 'var(--accent-red)' }}>
                  Obfuscated Code Variant
                </div>
                <pre style={{
                  margin: 0,
                  padding: '16px',
                  fontFamily: 'var(--font-mono)',
                  fontSize: '0.8rem',
                  lineHeight: 1.5,
                  overflowY: 'auto',
                  flex: 1,
                  background: 'var(--bg-dark)'
                }}>
                  <code>{activeSample.obfuscated_code}</code>
                </pre>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column' }}>
                <div style={{ padding: '10px 16px', background: 'var(--bg-dark)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.78rem', fontWeight: 600, color: 'var(--accent-green)' }}>
                  Clean Ground Truth Reference
                </div>
                <pre style={{
                  margin: 0,
                  padding: '16px',
                  fontFamily: 'var(--font-mono)',
                  fontSize: '0.8rem',
                  lineHeight: 1.5,
                  overflowY: 'auto',
                  flex: 1,
                  background: 'var(--bg-dark)'
                }}>
                  <code>{activeSample.reference_code || '# No clean reference available for this sample'}</code>
                </pre>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
