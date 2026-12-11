"""
Class label mapping for TON_IoT (paper Table 3 + dataset reality).

Paper: 6 known classes, XSS + scanning held out as unknown.
Our merged CSV additionally contains `dos` (known) and `mitm`
(unknown) — deviations documented in docs/RESEARCH_ANALYSIS.md.
"""

KNOWN_CLASSES = {
    "normal": 0,
    "backdoor": 1,
    "injection": 2,
    "password": 3,
    "ddos": 4,
    "ransomware": 5,
    "dos": 6,
}

UNKNOWN_CLASSES = {
    "xss": 7,
    "scanning": 8,
    "mitm": 9,
}

CLASS_NAMES = {v: k for k, v in {**KNOWN_CLASSES, **UNKNOWN_CLASSES}.items()}

# Columns that are never features
NON_FEATURE_COLUMNS = {"label", "type", "attack_class", "src_ip", "dst_ip", "device", "source_file"}
