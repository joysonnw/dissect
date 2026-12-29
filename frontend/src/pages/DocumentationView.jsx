import React, { useState } from 'react';
import { 
  BookOpen, Shield, Cpu, Database, CheckCircle2, Layers, 
  Terminal, FileCode, GitBranch, AlertTriangle, ExternalLink
} from 'lucide-react';

export default function DocumentationView() {
  const [activeTab, setActiveTab] = useState('methodology'); // 'methodology', 'model', 'dataset', 'safety', 'glossary'

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '36px 48px', maxWidth: '1400px', margin: '0 auto', width: '100%' }}>
      {/* Header */}
      <div style={{ marginBottom: '32px' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '4px 10px', background: 'var(--accent-cyan-dim)', border: '1px solid var(--accent-cyan-glow)', borderRadius: '16px', marginBottom: '12px' }}>
          <BookOpen size={14} color="var(--accent-cyan)" />
          <span style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: '0.06em', color: 'var(--accent-cyan)', textTransform: 'uppercase' }}>
            System Architecture &amp; Academic Reference
          </span>
        </div>
        <h1 style={{ fontSize: '2.2rem', fontWeight: 800, margin: '0 0 8px', letterSpacing: '-0.02em' }}>
          Documentation &amp; Research Specifications
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem', margin: 0, maxWidth: '800px' }}>
          Comprehensive architectural specifications, mathematical definitions, model cards, and dataset documentation for the DISSECT research prototype.
        </p>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid var(--border-color)', marginBottom: '28px' }}>
        {[
          { id: 'methodology', label: '11-Step Pipeline', icon: Layers },
          { id: 'model', label: 'Model Card (CodeT5+)', icon: Cpu },
          { id: 'dataset', label: 'Dataset Card & Splitting', icon: Database },
          { id: 'safety', label: 'Safety & Non-Execution', icon: Shield },
          { id: 'glossary', label: 'Glossary & Notation', icon: BookOpen },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid var(--accent-cyan)' : '2px solid transparent',
                color: isActive ? 'var(--accent-cyan)' : 'var(--text-secondary)',
                fontWeight: isActive ? 700 : 500,
                padding: '10px 16px',
                fontSize: '0.88rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.15s'
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      {activeTab === 'methodology' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '24px' }}>
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: '0 0 12px' }}>
              The 11-Stage Discrete Reconstruction Pipeline
            </h2>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '20px' }}>
              DISSECT executes analysis through 11 deterministic, observable phases ensuring reproducible provenance from raw obfuscated payload to verified reconstruction.
            </p>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              {[
                { step: 1, name: 'Input Sanitization', desc: 'SHA-256 fingerprinting, 500KB size constraint assertion, static string parsing without compilation.' },
                { step: 2, name: 'Lexical Analysis', desc: 'Token stream generation, Shannon character entropy calculation, keyword-to-identifier density ratio.' },
                { step: 3, name: 'AST Extraction', desc: 'Hierarchical abstract syntax tree traversal, node frequency histograms, and maximum branch depth profiling.' },
                { step: 4, name: 'CFG Generation', desc: 'NetworkX basic block flow graph generation, cyclomatic complexity $M = E - N + 2P$, and branch categorization.' },
                { step: 5, name: 'Obfuscation Detection', desc: '11 rule-based pattern detectors identifying mangling, opaque predicates, flattening, and encoding.' },
                { step: 6, name: 'Structural Priors', desc: 'Conditioning prompt synthesis injecting AST node frequencies and basic-block topology into the encoder.' },
                { step: 7, name: 'Neural Deobfuscation', desc: 'CodeT5+ transformer seq2seq inference utilizing deterministic beam search decoding ($k=4$).' },
                { step: 8, name: 'Syntax Repair Loop', desc: 'Iterative 3-cycle AST validation repairing parenthesis mismatches, unclosed quotes, and indentation slips.' },
                { step: 9, name: 'Semantic Mapping', desc: 'Categorizing operational behaviors (file, network, process, crypto) and extracting string indicators (IOCs).' },
                { step: 10, name: 'Confidence Engine', desc: 'Multi-factor weighted scoring dynamically switching between Blind Mode and Ground Truth Reference Mode.' },
                { step: 11, name: 'Dossier Assembly', desc: 'Synthesis of the 14-section forensic dossier and export of JSON, HTML, and PDF artifacts.' },
              ].map(s => (
                <div key={s.step} style={{ background: 'var(--bg-dark)', padding: '14px 16px', borderRadius: '6px', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem', color: 'var(--accent-cyan)', fontWeight: 700 }}>
                      STAGE {s.step.toString().padStart(2, '0')}
                    </span>
                    <strong style={{ fontSize: '0.88rem' }}>{s.name}</strong>
                  </div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: 1.4 }}>
                    {s.desc}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'model' && (
        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '24px' }}>
          <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: '0 0 12px' }}>
            Model Card: Salesforce CodeT5+ (220M / 770M)
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '24px' }}>
            <div style={{ background: 'var(--bg-dark)', padding: '14px', borderRadius: '6px' }}>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>Architecture</div>
              <div style={{ fontSize: '1rem', fontWeight: 700, marginTop: '4px' }}>Encoder-Decoder Transformer</div>
            </div>
            <div style={{ background: 'var(--bg-dark)', padding: '14px', borderRadius: '6px' }}>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>Pretraining Objective</div>
              <div style={{ fontSize: '1rem', fontWeight: 700, marginTop: '4px' }}>Span Denoising &amp; Causal LM</div>
            </div>
            <div style={{ background: 'var(--bg-dark)', padding: '14px', borderRadius: '6px' }}>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>Inference Decoding</div>
              <div style={{ fontSize: '1rem', fontWeight: 700, marginTop: '4px' }}>Deterministic Beam Search (k=4)</div>
            </div>
          </div>

          <h3 style={{ fontSize: '0.98rem', fontWeight: 700, margin: '0 0 8px' }}>Structural Prompt Representation</h3>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '16px' }}>
            To anchor the model and prevent hallucination of non-existent libraries, the input token sequence is prepended with a serialized structural header containing AST node counts, cyclomatic complexity bounds, and basic block branch targets.
          </p>

          <h3 style={{ fontSize: '0.98rem', fontWeight: 700, margin: '0 0 8px' }}>Iterative Syntax Repair Loop</h3>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
            Raw generative models occasionally truncate closing delimiters. DISSECT wraps model output in a deterministic 3-cycle repair loop that validates the candidate string via Python&apos;s native compiler. Syntax errors trigger automatic balancing of brackets, parenthesis, string literals, and indentation levels without altering statements.
          </p>
        </div>
      )}

      {activeTab === 'dataset' && (
        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '24px' }}>
          <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: '0 0 12px' }}>
            Dataset Card: DISSECT-100 Benchmark
          </h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '20px' }}>
            The dataset comprises 100 functional, standalone benign Python programs ($P001$ to $P100$) covering 10 software domains, transformed across 4 distinct obfuscation engines yielding 400 total experimental samples.
          </p>

          <h3 style={{ fontSize: '0.98rem', fontWeight: 700, margin: '0 0 8px' }}>Zero Data Leakage Guarantee</h3>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '16px' }}>
            Unlike naive splitting which partitions samples randomly, DISSECT enforces strict <strong>Program ID Partitioning</strong>:
          </p>
          <ul style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.6, paddingLeft: '20px', margin: '0 0 20px' }}>
            <li><strong>Training Split:</strong> Programs $P001$ through $P070$ (280 samples).</li>
            <li><strong>Validation Split:</strong> Programs $P071$ through $P085$ (60 samples).</li>
            <li><strong>Held-Out Test Split:</strong> Programs $P086$ through $P100$ (60 samples).</li>
          </ul>
          <div style={{ padding: '12px 16px', background: 'rgba(34, 197, 94, 0.1)', border: '1px solid var(--accent-green)', borderRadius: '6px', fontSize: '0.8rem', color: 'var(--accent-green)', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CheckCircle2 size={16} />
            Overlap across train/val/test splits: <strong>0.00%</strong>. No function, AST structure, or identifier from the test set ever enters training.
          </div>
        </div>
      )}

      {activeTab === 'safety' && (
        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
            <Shield size={24} color="var(--accent-green)" />
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0 }}>
              Safety and Non-Execution Policy
            </h2>
          </div>

          <div style={{ padding: '16px', background: 'rgba(255, 170, 0, 0.1)', border: '1px solid var(--accent-yellow)', borderRadius: '6px', marginBottom: '20px', color: 'var(--accent-yellow)', fontSize: '0.82rem', lineHeight: 1.5 }}>
            <strong style={{ display: 'block', marginBottom: '4px' }}>STRICT NON-EXECUTION INVARIANT:</strong>
            DISSECT strictly forbids dynamic code execution, subprocess spawning, containerized sandboxing, or eval/exec of submitted scripts.
          </div>

          <h3 style={{ fontSize: '0.98rem', fontWeight: 700, margin: '0 0 8px' }}>Static-Only Analysis</h3>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '16px' }}>
            All insights—including Abstract Syntax Trees, Control Flow Graphs, Shannon entropy, and operational behavioral tags—are derived exclusively through static lexical tokenization and AST inspection via Python&apos;s standard library <code>ast</code> module.
          </p>

          <h3 style={{ fontSize: '0.98rem', fontWeight: 700, margin: '0 0 8px' }}>Neutral Terminology</h3>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
            DISSECT adheres to the principle that <strong>&quot;Obfuscation != Malware&quot;</strong>. Code transformations are described in neutral engineering terms (e.g., &quot;Mangled Identifiers&quot;, &quot;Dynamic Evaluation Call&quot;, &quot;Network Socket Invocation&quot;) rather than speculative threat classifications.
          </p>
        </div>
      )}

      {activeTab === 'glossary' && (
        <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '24px' }}>
          <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: '0 0 16px' }}>
            Forensic Glossary &amp; Technical Notation
          </h2>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
            {[
              { term: 'AST (Abstract Syntax Tree)', def: 'Hierarchical tree representation of the abstract syntactic structure of source code written in a programming language.' },
              { term: 'CFG (Control Flow Graph)', def: 'Directed graph whose nodes represent basic blocks and whose edges represent jump and branch paths.' },
              { term: 'CodeBLEU', def: 'Code evaluation metric combining n-gram token match, weighted keyword match, AST syntax tree match, and data flow alignment.' },
              { term: 'Blind Mode', def: 'Operational evaluation mode executed on real-world unseen code where ground truth source is absent; confidence is calculated from structural plausibility.' },
              { term: 'Reference Mode', def: 'Controlled research mode where clean original source is provided, allowing ground-truth CodeBLEU, AST similarity, and token match comparison.' },
              { term: 'Cyclomatic Complexity', def: 'Quantitative measure of independent execution paths through source code: $M = E - N + 2P$.' },
              { term: 'Shannon Entropy', def: 'Logarithmic measure of information density and unpredictability in character frequencies; spikes under encryption and Base64 packing.' },
              { term: 'Opaque Predicate', def: 'A conditional expression whose outcome is predetermined at design time but difficult to deduce statically without analysis.' },
            ].map((item, idx) => (
              <div key={idx} style={{ background: 'var(--bg-dark)', padding: '12px 14px', borderRadius: '6px', border: '1px solid var(--border-subtle)' }}>
                <strong style={{ fontSize: '0.85rem', color: 'var(--accent-cyan)', display: 'block', marginBottom: '4px' }}>
                  {item.term}
                </strong>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', margin: 0, lineHeight: 1.4 }}>
                  {item.def}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
