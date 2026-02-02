#!/usr/bin/env python
"""Test fixed AI client decision mapping"""
import sys
sys.path.insert(0, 'C:\\ai\\workitems\\aiengine\\refactored\\apps\\precheck_processor')

from clients.ai_engine_client import AIEngineClient

client = AIEngineClient('http://10.39.135.68:31448')

print("="*70)
print("TESTING FIXED DECISION MAPPING (using confidence score)")
print("="*70)
print()

test_cases = [
    {'name': 'GFX S3', 'error_code': '0x0010040100000015', 'severity': 'S3', 'ingredient': 'GFX', 'precheck': 'BATCHK'},
    {'name': 'NEURAL_PROCESSOR S2', 'error_code': '0x0010040100000025', 'severity': 'S2', 'ingredient': 'NEURAL_PROCESSOR', 'precheck': 'BATCHK'},
    {'name': 'WIFI S1', 'error_code': '0x0010050100000001', 'severity': 'S1', 'ingredient': 'WIFI', 'precheck': 'BINARYSCANCHK'},
]

for test in test_cases:
    result = client.predict(
        error_code=test['error_code'],
        severity=test['severity'],
        description=f"Test {test['name']}",
        message="Test message",
        file_path="test.sys",
        precheck_name=test['precheck'],
        ingredient=test['ingredient']
    )
    print(f"{test['name']:25} | Confidence: {result['confidence']:6.2%} | Decision: {result['decision']}")

print()
print("="*70)
print("EXPECTED RESULTS:")
print("="*70)
print("All predictions: 12% confidence -> REQUIRE_MANUAL_REVIEW")
print("(Because 12% falls in 5-70% uncertainty zone)")
print()
