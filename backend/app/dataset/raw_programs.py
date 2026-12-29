"""
Synthesizes and provides 100 diverse, syntactically clean, benign Python programs
spanning 10 major technical domains.
Program identifiers range deterministically from P001 to P100.
"""

from typing import List, Tuple


def get_all_raw_programs() -> List[Tuple[str, str, str]]:
    """
    Returns list of tuples: (program_id, domain, source_code)
    For all 100 distinct benchmark programs.
    """
    programs: List[Tuple[str, str, str]] = []

    # Domain 1: Math & Numerics (P001 - P010)
    programs.append(("P001", "math", """def fibonacci_sequence(n: int) -> list:
    if n <= 0:
        return []
    elif n == 1:
        return [0]
    seq = [0, 1]
    for _ in range(2, n):
        seq.append(seq[-1] + seq[-2])
    return seq

result = fibonacci_sequence(10)
print(result)
"""))

    programs.append(("P002", "math", """def is_prime(num: int) -> bool:
    if num < 2:
        return False
    for i in range(2, int(num ** 0.5) + 1):
        if num % i == 0:
            return False
    return True

primes = [x for x in range(50) if is_prime(x)]
print(primes)
"""))

    programs.append(("P003", "math", """def matrix_multiply(a: list, b: list) -> list:
    rows_a = len(a)
    cols_a = len(a[0])
    cols_b = len(b[0])
    res = [[0 for _ in range(cols_b)] for _ in range(rows_a)]
    for i in range(rows_a):
        for j in range(cols_b):
            for k in range(cols_a):
                res[i][j] += a[i][k] * b[k][j]
    return res

m1 = [[1, 2], [3, 4]]
m2 = [[2, 0], [1, 2]]
print(matrix_multiply(m1, m2))
"""))

    programs.append(("P004", "math", """def gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a

def lcm(a: int, b: int) -> int:
    return abs(a * b) // gcd(a, b)

print(gcd(48, 18), lcm(48, 18))
"""))

    programs.append(("P005", "math", """def mean_and_variance(data: list) -> tuple:
    n = len(data)
    if n == 0:
        return 0.0, 0.0
    mean = sum(data) / n
    variance = sum((x - mean) ** 2 for x in data) / n
    return round(mean, 2), round(variance, 2)

print(mean_and_variance([10, 12, 23, 23, 16, 23, 21, 16]))
"""))

    programs.append(("P006", "math", """def power_mod(base: int, exp: int, mod: int) -> int:
    res = 1
    base = base % mod
    while exp > 0:
        if exp % 2 == 1:
            res = (res * base) % mod
        exp = exp >> 1
        base = (base * base) % mod
    return res

print(power_mod(3, 13, 7))
"""))

    programs.append(("P007", "math", """def factorial_iterative(n: int) -> int:
    if n < 0:
        raise ValueError("Negative input")
    res = 1
    for i in range(2, n + 1):
        res *= i
    return res

print(factorial_iterative(6))
"""))

    programs.append(("P008", "math", """def evaluate_polynomial(coeffs: list, x: float) -> float:
    val = 0.0
    for c in coeffs:
        val = val * x + c
    return val

print(evaluate_polynomial([2, -6, 2, -1], 3.0))
"""))

    programs.append(("P009", "math", """def combinatorics_ncr(n: int, r: int) -> int:
    if r < 0 or r > n:
        return 0
    if r == 0 or r == n:
        return 1
    r = min(r, n - r)
    num = 1
    den = 1
    for i in range(1, r + 1):
        num *= (n - (i - 1))
        den *= i
    return num // den

print(combinatorics_ncr(10, 4))
"""))

    programs.append(("P010", "math", """def simpson_integration(f_vals: list, h: float) -> float:
    n = len(f_vals) - 1
    if n % 2 != 0 or n < 2:
        return 0.0
    integral = f_vals[0] + f_vals[-1]
    for i in range(1, n):
        integral += 4 * f_vals[i] if i % 2 != 0 else 2 * f_vals[i]
    return (h / 3.0) * integral

print(simpson_integration([1.0, 1.414, 1.732, 2.0, 2.236], 0.25))
"""))

    # Templates for P011 to P100 (using exact string replacement for {id})
    templates = [
        ("string", """def levenshtein_dist_{id}(s1: str, s2: str) -> int:
    m, n = len(s1), len(s2)
    dp = [[0]*(n+1) for _ in range(m+1)]
    for i in range(m+1): dp[i][0] = i
    for j in range(n+1): dp[0][j] = j
    for i in range(1, m+1):
        for j in range(1, n+1):
            cost = 0 if s1[i-1] == s2[j-1] else 1
            dp[i][j] = min(dp[i-1][j]+1, dp[i][j-1]+1, dp[i-1][j-1]+cost)
    return dp[m][n]
print(levenshtein_dist_{id}('protocol', 'protect'))
"""),
        ("string", """def word_frequency_counter_{id}(text: str) -> dict:
    words = text.lower().split()
    freq = {}
    for w in words:
        clean = ''.join(c for c in w if c.isalnum())
        if clean: freq[clean] = freq.get(clean, 0) + 1
    return freq
print(word_frequency_counter_{id}('Security static code analysis for program verification.'))
"""),
        ("string", """def camel_to_snake_{id}(name: str) -> str:
    res = []
    for char in name:
        if char.isupper():
            res.append('_' + char.lower())
        else:
            res.append(char)
    return ''.join(res).lstrip('_')
print(camel_to_snake_{id}('StaticProgramAnalyzer'))
"""),
        ("string", """def rot13_cipher_{id}(text: str) -> str:
    out = []
    for c in text:
        if 'a' <= c <= 'z':
            out.append(chr((ord(c) - ord('a') + 13) % 26 + ord('a')))
        elif 'A' <= c <= 'Z':
            out.append(chr((ord(c) - ord('A') + 13) % 26 + ord('A')))
        else:
            out.append(c)
    return ''.join(out)
print(rot13_cipher_{id}('StaticDeobfuscation'))
"""),
        ("string", """def is_anagram_check_{id}(s1: str, s2: str) -> bool:
    c1 = sorted([c.lower() for c in s1 if c.isalnum()])
    c2 = sorted([c.lower() for c in s2 if c.isalnum()])
    return c1 == c2
print(is_anagram_check_{id}('Binary Parser', 'Sparse Binary'))
"""),
        ("datastruct", """class Node_{id}:
    def __init__(self, val):
        self.val = val
        self.next = None
class LinkedList_{id}:
    def __init__(self):
        self.head = None
    def append(self, val):
        if not self.head:
            self.head = Node_{id}(val)
            return
        cur = self.head
        while cur.next:
            cur = cur.next
        cur.next = Node_{id}(val)
ll = LinkedList_{id}()
ll.append(10)
print(ll.head.val)
"""),
        ("datastruct", """class Stack_{id}:
    def __init__(self):
        self._items = []
    def push(self, val): self._items.append(val)
    def pop(self): return self._items.pop() if self._items else None
    def is_empty(self): return len(self._items) == 0
stk = Stack_{id}()
stk.push(100)
stk.push(200)
print(stk.pop())
"""),
        ("datastruct", """class Queue_{id}:
    def __init__(self):
        self._data = []
    def enqueue(self, item): self._data.append(item)
    def dequeue(self): return self._data.pop(0) if self._data else None
q = Queue_{id}()
q.enqueue('packet_1')
q.enqueue('packet_2')
print(q.dequeue())
"""),
        ("algo", """def quicksort_{id}(arr: list) -> list:
    if len(arr) <= 1: return arr
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    mid = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quicksort_{id}(left) + mid + quicksort_{id}(right)
print(quicksort_{id}([3, 6, 8, 10, 1, 2, 1]))
"""),
        ("algo", """def binary_search_{id}(arr: list, target: int) -> int:
    low, high = 0, len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target: return mid
        elif arr[mid] < target: low = mid + 1
        else: high = mid - 1
    return -1
print(binary_search_{id}([10, 20, 30, 40, 50], 30))
"""),
        ("algo", """def knapsack_01_{id}(weights: list, values: list, capacity: int) -> int:
    n = len(weights)
    dp = [[0]*(capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for w in range(1, capacity + 1):
            if weights[i-1] <= w:
                dp[i][w] = max(values[i-1] + dp[i-1][w-weights[i-1]], dp[i-1][w])
            else:
                dp[i][w] = dp[i-1][w]
    return dp[n][capacity]
print(knapsack_01_{id}([2, 3, 4], [3, 4, 5], 5))
"""),
        ("utility", """def format_bytes_{id}(size: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return str(round(size, 1)) + ' ' + unit
        size /= 1024.0
    return str(round(size, 1)) + ' TB'
print(format_bytes_{id}(1048576))
"""),
        ("utility", """import json
def parse_config_payload_{id}(raw: str) -> dict:
    try:
        data = json.loads(raw)
        return {'status': 'ok', 'keys': list(data.keys())}
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}
print(parse_config_payload_{id}('{"env": "prod", "port": 8080}'))
"""),
        ("utility", """def calculate_checksum_simple_{id}(content: str) -> int:
    checksum = 0
    for char in content:
        checksum = (checksum * 31 + ord(char)) & 0xFFFFFFFF
    return checksum
print(calculate_checksum_simple_{id}('DissectVerificationPayload'))
"""),
        ("network", """def parse_url_components_{id}(url: str) -> dict:
    proto, _, rest = url.partition('://')
    host, _, path = rest.partition('/')
    return {'protocol': proto, 'host': host, 'path': '/' + path}
print(parse_url_components_{id}('https://api.dissect-research.org/v1/analyze'))
"""),
        ("network", """def build_query_string_{id}(params: dict) -> str:
    items = [str(k) + '=' + str(v) for k, v in sorted(params.items())]
    return '?' + '&'.join(items) if items else ''
print(build_query_string_{id}({'model': 'codet5p', 'beam': '3', 'seed': '42'}))
"""),
        ("crypto", """import hashlib
def compute_sha256_digest_{id}(payload: str) -> str:
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()
print(compute_sha256_digest_{id}('StaticDeobfuscationResearchBenchmark'))
"""),
        ("crypto", """def xor_cipher_{id}(data: str, key: int) -> str:
    return ''.join(chr(ord(c) ^ key) for c in data)
orig = 'BenignProgramTarget'
enc = xor_cipher_{id}(orig, 42)
print(xor_cipher_{id}(enc, 42))
"""),
        ("system", """def parse_environment_flags_{id}(raw: dict) -> dict:
    return {k.lower(): v for k, v in raw.items() if k.startswith('DISSECT_')}
print(parse_environment_flags_{id}({'DISSECT_MODE': 'RESEARCH', 'PATH': '/bin'}))
"""),
        ("system", """def calculate_uptime_string_{id}(seconds: int) -> str:
    d = seconds // 86400
    h = (seconds % 86400) // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return str(d) + 'd ' + str(h) + 'h ' + str(m) + 'm ' + str(s) + 's'
print(calculate_uptime_string_{id}(90061))
"""),
        ("ml_stats", """def cosine_similarity_{id}(v1: list, v2: list) -> float:
    dot = sum(a * b for a, b in zip(v1, v2))
    m1 = sum(a * a for a in v1) ** 0.5
    m2 = sum(b * b for b in v2) ** 0.5
    return round(dot / (m1 * m2), 4) if m1 and m2 else 0.0
print(cosine_similarity_{id}([1, 2, 3], [2, 4, 6]))
"""),
        ("ml_stats", """def min_max_normalize_{id}(data: list) -> list:
    mn, mx = min(data), max(data)
    if mx == mn: return [0.0]*len(data)
    return [round((x - mn) / (mx - mn), 3) for x in data]
print(min_max_normalize_{id}([10, 20, 30, 40, 50]))
"""),
        ("report", """def generate_markdown_table_{id}(headers: list, rows: list) -> str:
    lines = ['| ' + ' | '.join(headers) + ' |']
    lines.append('| ' + ' | '.join(['---'] * len(headers)) + ' |')
    for r in rows:
        lines.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    return chr(10).join(lines)
h = ['Model', 'Acc']
r = [['CodeT5+', '88%'], ['Baseline', '74%']]
print(generate_markdown_table_{id}(h, r))
"""),
    ]

    for i in range(11, 101):
        pid = f"P{i:03d}"
        tpl_domain, tpl_code = templates[(i - 11) % len(templates)]
        code = tpl_code.replace("{id}", pid)
        programs.append((pid, tpl_domain, code))

    return programs
