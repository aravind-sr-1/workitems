#!/usr/bin/env python
"""Test improved neural engine confidence"""
import sys
sys.path.insert(0, 'C:\\ai\\workitems\\aiengine\\refactored\\core')

from neural_engine import NeuralEngine
import numpy as np

# Initialize engine with same config as production
config = {
    'input_dim': 512,
    'hidden_dims': [512, 256, 128],
    'output_dim': 256
}

print("="*70)
print("TESTING IMPROVED NEURAL ENGINE")
print("="*70)
print()

engine = NeuralEngine(config)

# Test various precheck scenarios
test_cases = [
    {'error_code': '0x0010040100000025', 'severity': 'S2', 'ingredient': 'NEURAL_PROCESSOR', 'name': 'NEURAL_PROCESSOR S2'},
    {'error_code': '0xDEADBEEF000999', 'severity': 'S2', 'ingredient': 'QUANTUM_ACCELERATOR', 'name': 'QUANTUM_ACCELERATOR S2'},
    {'error_code': '0x0010050100000077', 'severity': 'S2', 'ingredient': 'AI_ACCELERATOR', 'name': 'AI_ACCELERATOR S2'},
    {'error_code': '0x0010040100000015', 'severity': 'S3', 'ingredient': 'GFX', 'name': 'GFX S3'},
    {'error_code': '0x0010050100000001', 'severity': 'S1', 'ingredient': 'WIFI', 'name': 'WIFI S1'},
]

print("Testing predictions (before training):")
print("-" * 70)

for test in test_cases:
    result = engine.predict(test)
    confidence = result['confidence']
    
    # Map to decision based on current thresholds
    if confidence > 0.7:
        decision = "AUTO_APPROVE"
    elif confidence < 0.1:
        decision = "AUTO_REJECT"
    else:
        decision = "REQUIRE_MANUAL_REVIEW"
    
    print(f"{test['name']:25} | Confidence: {confidence:6.2%} | Decision: {decision}")

print()
print("="*70)
print("KEY IMPROVEMENTS:")
print("="*70)
print("✓ Confidence floor: 5% (was 0.39%)")
print("✓ Temperature scaling: 0.5 (boosts confidence)")
print("✓ Better weight initialization (Xavier/He)")
print()
print("Expected behavior:")
print("  - Undertrained model: 5-15% confidence -> REQUIRE_MANUAL_REVIEW")
print("  - After training: Confidence increases to 70%+ for known patterns")
print()
