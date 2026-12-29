/**
 * API Service for DISSECT.
 * Connects to FastAPI backend and provides preset benchmark samples.
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001/api/v1';

export const PRESET_SAMPLES = {
  clean: {
    name: "P001: Clean Fibonacci (Reference)",
    code: `def fibonacci_sequence(n: int) -> list:
    """Computes Fibonacci sequence up to n terms."""
    if n <= 0:
        return []
    elif n == 1:
        return [0]
    seq = [0, 1]
    for _ in range(2, n):
        seq.append(seq[-1] + seq[-2])
    return seq

result = fibonacci_sequence(10)
print("Computed sequence:", result)
`,
    reference: `def fibonacci_sequence(n: int) -> list:
    if n <= 0:
        return []
    elif n == 1:
        return [0]
    seq = [0, 1]
    for _ in range(2, n):
        seq.append(seq[-1] + seq[-2])
    return seq

result = fibonacci_sequence(10)
print("Computed sequence:", result)
`
  },
  ast_mangled: {
    name: "P001: AST Identifier Mangling + Opaque Predicate",
    code: `if False:
    'opaque_predicate_bogus_branch'

def _0x7b2a(_0x9f1c: int) -> list:
    if _0x9f1c <= 0:
        return []
    elif _0x9f1c == 1:
        return [0]
    _0x4d8e = [0, 1]
    for _0x1a2b in range(2, _0x9f1c):
        _0x4d8e.append(_0x4d8e[-1] + _0x4d8e[-2])
    return _0x4d8e

_0x3c5f = _0x7b2a(10)
print('Computed sequence:', _0x3c5f)
`,
    reference: `def fibonacci_sequence(n: int) -> list:
    if n <= 0:
        return []
    elif n == 1:
        return [0]
    seq = [0, 1]
    for _ in range(2, n):
        seq.append(seq[-1] + seq[-2])
    return seq

result = fibonacci_sequence(10)
print("Computed sequence:", result)
`
  },
  token_encoded: {
    name: "P051: Token Minification & Base64 String Encoding",
    code: `import base64
def parse_url_components(url):
    proto, _, rest = url.partition(__import__('base64').b64decode(b'Oi8v').decode())
    host, _, path = rest.partition(__import__('base64').b64decode(b'Lw==').decode())
    return {__import__('base64').b64decode(b'cHJvdG9jb2w=').decode(): proto, __import__('base64').b64decode(b'aG9zdA==').decode(): host, __import__('base64').b64decode(b'cGF0aA==').decode(): '/' + path}
print(parse_url_components('https://api.dissect-research.org/v1/analyze'))
`,
    reference: `def parse_url_components(url):
    proto, _, rest = url.partition('://')
    host, _, path = rest.partition('/')
    return {'protocol': proto, 'host': host, 'path': '/' + path}
print(parse_url_components('https://api.dissect-research.org/v1/analyze'))
`
  },
  control_flow_flattened: {
    name: "P007: Custom Control-Flow Flattening (State Machine)",
    code: `# [DISSECT: Custom Control-Flow Flattening Obfuscation]
import base64
_dispatcher_state = 10
_state_table = {
    10: b'def factorial_iterative(n: int) -> int:',
    20: b'    res = 1',
    30: b'    for i in range(2, n + 1):',
    40: b'        res *= i',
    50: b'    return res',
    60: b'print(factorial_iterative(6))',
}
while _dispatcher_state in _state_table:
    _next_op = base64.b64decode(_state_table[_dispatcher_state]).decode()
    exec(_next_op, globals())
    _dispatcher_state += 10
`,
    reference: `def factorial_iterative(n: int) -> int:
    res = 1
    for i in range(2, n + 1):
        res *= i
    return res
print(factorial_iterative(6))
`
  },
  pyarmor_simulation: {
    name: "P061: PyArmor-like Bytecode Loader Wrapper",
    code: `# -*- coding: utf-8 -*-
# Protected by PyArmor (Simulation Engine v1.0.0)
__pyarmor__(__name__, __file__, b'aW1wb3J0IGhhc2hsaWIKZGVmIGNvbXB1dGVfc2hh...')

import base64 as _pyarmor_b64
_pyarmor_runtime_blob = b"""aW1wb3J0IGhhc2hsaWIKZGVmIGNvbXB1dGVfc2hhMjU2X2RpZ2VzdChwYXlsb2FkOiBzdHIpIC0+IHN0cjoKICAgIHJldHVybiBoYXNobGliLnNoYTI1NihwYXlsb2FkLmVuY29kZSgndXRmLTgnKSkuaGV4ZGlnZXN0KCkKcHJpbnQoY29tcHV0ZV9zaGEyNTZfZGlnZXN0KCdTdGF0aWNEZW9iZnVzY2F0aW9uUmVzZWFyY2hCZW5jaG1hcmsnKSkK"""

def _pyarmor_bootstrap():
    _raw_bytes = _pyarmor_b64.b64decode(_pyarmor_runtime_blob)
    return compile(_raw_bytes.decode('utf-8'), '<dissect_pyarmor_virtual>', 'exec')

exec(_pyarmor_bootstrap(), globals())
`,
    reference: `import hashlib
def compute_sha256_digest(payload: str) -> str:
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()
print(compute_sha256_digest('StaticDeobfuscationResearchBenchmark'))
`
  },
  nested_exec_payload: {
    name: "P008: Nested Exec Payload & Lambda Unwrapping",
    code: `_0x4a2c = "Alice"
_0xb1f9 = lambda _0x3e1d: exec(
    bytes.fromhex("646566206772656574286e616d65293a0a202020206d657373616765203d20662257656c636f6d65206261636b2c207b6e616d657d21220a202020207072696e74286d657373616765290a6772656574285f30783365316429").decode("utf-8")
)
_0xb1f9(_0x4a2c)
`,
    reference: `name = "Alice"

def greet(name):
    message = f"Welcome back, {name}!"
    print(message)

greet(name)
`
  },
  xor_generator_payload: {
    name: "P009: XOR Generator & Higher-Order Lambda Dispatch",
    code: `(lambda _, __, ___: _("".join(___(c ^ 42) for c in __)))(
    exec,
    [82, 88, 83, 68, 94, 2, 12, 98, 79, 70, 70, 69, 22, 10, 125, 69, 88, 70, 78, 11, 12, 3],
    chr
)
`,
    reference: `# Decoded payload: xrynt(&Hello< World!&)
# Statically evaluated from integer XOR array and generator comprehension
`
  }
};

export async function analyzeCode(payload) {
  const resp = await fetch(`${API_BASE_URL}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Analysis request failed');
  }
  return await resp.json();
}

export async function getTaskStatus(taskId) {
  const resp = await fetch(`${API_BASE_URL}/task/${taskId}`);
  if (!resp.ok) throw new Error('Task query failed');
  return await resp.json();
}

export async function getDatasetStatistics() {
  const resp = await fetch(`${API_BASE_URL}/dataset/statistics`);
  if (!resp.ok) throw new Error('Dataset statistics query failed');
  return await resp.json();
}

export async function getDatasetSamples(limit = 20, split = null) {
  let url = `${API_BASE_URL}/dataset/samples?limit=${limit}`;
  if (split) url += `&split=${split}`;
  const resp = await fetch(url);
  if (!resp.ok) throw new Error('Failed to load dataset samples');
  return await resp.json();
}

export async function runAblationStudy(maxTestSamples = 8) {
  const resp = await fetch(`${API_BASE_URL}/evaluation/ablation`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ max_test_samples: maxTestSamples })
  });
  if (!resp.ok) throw new Error('Ablation study failed');
  return await resp.json();
}

export async function getLatestAblation() {
  const resp = await fetch(`${API_BASE_URL}/evaluation/latest`);
  if (!resp.ok) throw new Error('Failed to fetch latest ablation');
  return await resp.json();
}

export async function getAnalysis(analysisId) {
  const resp = await fetch(`${API_BASE_URL}/analysis/${analysisId}`);
  if (!resp.ok) throw new Error('Failed to retrieve analysis result');
  return await resp.json();
}

export async function getAnalysisStatus(analysisId) {
  const resp = await fetch(`${API_BASE_URL}/analysis/${analysisId}/status`);
  if (!resp.ok) throw new Error('Failed to retrieve analysis status');
  return await resp.json();
}

export async function getAnalysisHistory() {
  const resp = await fetch(`${API_BASE_URL}/history`);
  if (!resp.ok) throw new Error('Failed to retrieve analysis history');
  return await resp.json();
}

export async function uploadFile(formData) {
  const resp = await fetch(`${API_BASE_URL}/upload`, {
    method: 'POST',
    body: formData,
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'File upload failed');
  }
  return await resp.json();
}

export function getReportDownloadUrl(analysisId, format = 'html') {
  return `${API_BASE_URL}/analysis/${analysisId}/report?format=${format}`;
}

// ===================== Scan Scope, Discovery & Monitoring =====================

export async function getScanConfig() {
  const resp = await fetch(`${API_BASE_URL}/scan/config`);
  if (!resp.ok) throw new Error('Failed to retrieve scan configuration');
  return await resp.json();
}

export async function addScanRoot(path) {
  const resp = await fetch(`${API_BASE_URL}/scan/roots`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to add scan root');
  }
  return await resp.json();
}

export async function removeScanRoot(path) {
  const resp = await fetch(`${API_BASE_URL}/scan/roots`, {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to remove scan root');
  }
  return await resp.json();
}

export async function addCustomExclusion(pattern) {
  const resp = await fetch(`${API_BASE_URL}/scan/exclusions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pattern }),
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to add exclusion');
  }
  return await resp.json();
}

export async function removeCustomExclusion(pattern) {
  const resp = await fetch(`${API_BASE_URL}/scan/exclusions?pattern=${encodeURIComponent(pattern)}`, {
    method: 'DELETE',
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to remove exclusion');
  }
  return await resp.json();
}

export async function startScan(deepInspect = true) {
  const resp = await fetch(`${API_BASE_URL}/scan/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ deep_inspect_candidates: deepInspect }),
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to start scan');
  }
  return await resp.json();
}

export async function cancelScan() {
  const resp = await fetch(`${API_BASE_URL}/scan/cancel`, {
    method: 'POST',
  });
  if (!resp.ok) throw new Error('Failed to cancel scan');
  return await resp.json();
}

export async function getDiscoveredFiles(limit = 100) {
  const resp = await fetch(`${API_BASE_URL}/scan/discovered?limit=${limit}`);
  if (!resp.ok) throw new Error('Failed to load discovered files');
  return await resp.json();
}

export async function startMonitor() {
  const resp = await fetch(`${API_BASE_URL}/monitor/start`, {
    method: 'POST',
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to start filesystem monitor');
  }
  return await resp.json();
}

export async function stopMonitor() {
  const resp = await fetch(`${API_BASE_URL}/monitor/stop`, {
    method: 'POST',
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to stop filesystem monitor');
  }
  return await resp.json();
}

export async function getLLMConfig() {
  const resp = await fetch(`${API_BASE_URL}/llm/config`);
  if (!resp.ok) throw new Error('Failed to load LLM configuration');
  return await resp.json();
}

export async function updateLLMConfig(payload) {
  const resp = await fetch(`${API_BASE_URL}/llm/config`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to update LLM configuration');
  }
  return await resp.json();
}

export async function requestLLMExplanation(analysisId) {
  const resp = await fetch(`${API_BASE_URL}/analysis/${analysisId}/explain`, {
    method: 'POST',
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to request LLM explanation');
  }
  return await resp.json();
}

export async function analyzeDiscoveredPath(path) {
  const resp = await fetch(`${API_BASE_URL}/scan/analyze_path`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  });
  if (!resp.ok) {
    const err = await resp.json();
    throw new Error(err.detail || 'Failed to analyze discovered path');
  }
  return await resp.json();
}

export function createEventSource() {
  return new EventSource(`${API_BASE_URL}/events`);
}


