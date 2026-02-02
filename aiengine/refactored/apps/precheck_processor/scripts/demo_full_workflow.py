#!/usr/bin/env python3
"""
Precheck Processor Full Workflow Demonstration

This script demonstrates the complete AI-powered precheck processing workflow:
1. Generates sample precheck events covering all prediction scenarios
2. Sends events to Kafka for processing
3. Monitors AI predictions (AUTO_APPROVE, AUTO_REJECT, REQUIRE_MANUAL_REVIEW)
4. Demonstrates human feedback submission for AI training
5. Verifies AI learning and statistics

Usage:
    python demo_full_workflow.py
    python demo_full_workflow.py --skip-kafka  # Use existing predictions
"""

import argparse
import os
import sys
import json
import time
import uuid
from datetime import datetime
from typing import List, Dict, Any
from kafka import KafkaProducer
import requests


class Colors:
    """ANSI color codes."""
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    MAGENTA = '\033[95m'
    BLUE = '\033[94m'
    GRAY = '\033[90m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_color(message: str, color: str = Colors.WHITE):
    """Print colored message."""
    print(f"{color}{message}{Colors.END}")


def print_header(title: str, width: int = 80):
    """Print formatted header."""
    print_color(f"\n{'=' * width}", Colors.CYAN)
    print_color(f" {title.center(width - 2)} ", Colors.CYAN)
    print_color(f"{'=' * width}\n", Colors.CYAN)


def generate_sample_events() -> List[Dict[str, Any]]:
    """
    Generate sample precheck events covering various scenarios.
    
    Returns:
        List of precheck event dictionaries
    """
    events = []
    
    # Event 1: Low severity error - Expected: AUTO_APPROVE
    events.append({
        "module": "platformci_precheck_demo_generator",
        "message_guid": str(uuid.uuid4()),
        "precheck_task_guid": str(uuid.uuid4()),
        "ingredient": "GFX",
        "version": "demo-gfx-v1.0.0-test-build",
        "granular_error": True,
        "precheck_raw_result": [
            {
                "precheck_name": "BATCHK",
                "result": "failure",
                "message": "Minor batch file validation warning",
                "severity": "S3",
                "error_codes": [{
                    "error": "0x0010040100000015",
                    "severity": "0x03",
                    "description": "Minor batch file syntax issue - non-critical",
                    "message": "Batch file has unused variable",
                    "file": "setup.bat"
                }]
            }
        ]
    })
    
    # Event 2: PARTIALLY UNKNOWN - New ingredient with standard error (medium confidence)
    events.append({
        "module": "platformci_precheck_demo_generator",
        "message_guid": str(uuid.uuid4()),
        "precheck_task_guid": str(uuid.uuid4()),
        "ingredient": "NEURAL_PROCESSOR",
        "version": "demo-npu-v1.0.0-new-hardware",
        "granular_error": True,
        "precheck_raw_result": [
            {
                "precheck_name": "BATCHK",
                "result": "failure",
                "message": "Neural processing unit batch validation - needs review",
                "severity": "S2",
                "error_codes": [{
                    "error": "0x0010040100000025",
                    "severity": "0x02",
                    "description": "NPU build script missing dependencies",
                    "message": "Build configuration incomplete for NPU",
                    "file": "build_npu.bat"
                }]
            }
        ]
    })
    
    # Event 3: COMPLETELY UNKNOWN - Exotic error code + new ingredient (AI uncertain)
    events.append({
        "module": "platformci_precheck_demo_generator",
        "message_guid": str(uuid.uuid4()),
        "precheck_task_guid": str(uuid.uuid4()),
        "ingredient": "QUANTUM_ACCELERATOR",
        "version": "demo-qpu-v0.1.0-experimental",
        "granular_error": True,
        "precheck_raw_result": [
            {
                "precheck_name": "QUANTUMVALIDCHK",
                "result": "failure",
                "message": "Quantum accelerator validation failed - unprecedented error",
                "severity": "S2",
                "error_codes": [{
                    "error": "0xDEADBEEF000999",
                    "severity": "0x02",
                    "description": "Quantum coherence validation failed - unknown to AI",
                    "message": "Qubit initialization sequence timeout",
                    "file": "quantum_hal.sys"
                }]
            }
        ]
    })
    
    # Event 4: MIXED CONFIDENCE - Known precheck but new ingredient (medium confidence)
    events.append({
        "module": "platformci_precheck_demo_generator",
        "message_guid": str(uuid.uuid4()),
        "precheck_task_guid": str(uuid.uuid4()),
        "ingredient": "AI_ACCELERATOR",
        "version": "demo-ai-chip-v2.0.0-next-gen",
        "granular_error": True,
        "precheck_raw_result": [
            {
                "precheck_name": "BINARYSCANCHK",
                "result": "failure",
                "message": "AI accelerator binary scan - pattern partially recognized",
                "severity": "S2",
                "error_codes": [{
                    "error": "0x0010050100000077",
                    "severity": "0x02",
                    "description": "Binary scan detected unusual patterns in AI accelerator driver",
                    "message": "Driver contains non-standard code structure",
                    "file": "ai_tensor_driver.sys"
                }]
            }
        ]
    })
    
    # Event 5: OpenVino with ORG RULES - Should go to manual review due to org policy
    events.append({
        "module": "platformci_precheck_demo_generator",
        "message_guid": str(uuid.uuid4()),
        "precheck_task_guid": str(uuid.uuid4()),
        "ingredient": "OpenVino",
        "version": "demo-openvino-v4.0.0-ml-pipeline",
        "granular_error": True,
        "precheck_raw_result": [
            {
                "precheck_name": "BATCHK",
                "result": "failure",
                "message": "OpenVino batch validation - org policy requires review",
                "severity": "S2",
                "error_codes": [{
                    "error": "0x0010040100000055",
                    "severity": "0x02",
                    "description": "OpenVino build configuration error",
                    "message": "ML framework dependencies version mismatch",
                    "file": "build_openvino.bat"
                }]
            }
        ]
    })
    
    # Event 6: COMPLETELY UNKNOWN - Futuristic tech with novel error
    events.append({
        "module": "platformci_precheck_demo_generator",
        "message_guid": str(uuid.uuid4()),
        "precheck_task_guid": str(uuid.uuid4()),
        "ingredient": "HOLOGRAPHIC_DISPLAY",
        "version": "demo-holo-v1.0.0-prototype",
        "granular_error": True,
        "precheck_raw_result": [
            {
                "precheck_name": "INFWCOSCHK",
                "result": "failure",
                "message": "Holographic display INF validation - new hardware class",
                "severity": "S2",
                "error_codes": [{
                    "error": "0x00100C0100000099",
                    "severity": "0x02",
                    "description": "Holographic display driver non-universal - new device class",
                    "message": "Light field modulator driver state separation unclear",
                    "file": "holo_projector.inf"
                }]
            }
        ]
    })
    
    # Event 7: KNOWN BAD PATTERN - Critical severity (AI should reject confidently)
    events.append({
        "module": "platformci_precheck_demo_generator",
        "message_guid": str(uuid.uuid4()),
        "precheck_task_guid": str(uuid.uuid4()),
        "ingredient": "WIFI",
        "version": "demo-wifi-v2.0.0-security-patch",
        "granular_error": True,
        "precheck_raw_result": [
            {
                "precheck_name": "BINARYSCANCHK",
                "result": "failure",
                "message": "Critical binary security issue detected",
                "severity": "S1",
                "error_codes": [{
                    "error": "0x0010050100000001",
                    "severity": "0x01",
                    "description": "Binary contains known security vulnerability pattern",
                    "message": "Driver has exploitable buffer overflow risk",
                    "file": "wifi_security.sys"
                }]
            }
        ]
    })
    
    return events


def send_to_kafka(events: List[Dict[str, Any]], kafka_config: Dict[str, str]) -> bool:
    """
    Send events to Kafka.
    
    Args:
        events: List of events to send
        kafka_config: Kafka configuration dictionary
        
    Returns:
        True if successful
    """
    try:
        producer = KafkaProducer(
            bootstrap_servers=kafka_config['bootstrap_servers'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        
        print_color(f"Connected to Kafka: {kafka_config['bootstrap_servers']}", Colors.GREEN)
        print_color(f"Topic: {kafka_config['topic']}\n", Colors.GRAY)
        
        for idx, event in enumerate(events, 1):
            ingredient = event['ingredient']
            message_guid = event['message_guid']
            
            # Send to Kafka
            future = producer.send(kafka_config['topic'], value=event)
            result = future.get(timeout=10)
            
            print_color(
                f"[{idx}/{len(events)}] Sent event: {ingredient} (GUID: {message_guid[:8]}...)",
                Colors.GREEN
            )
            print_color(f"  Partition: {result.partition}, Offset: {result.offset}", Colors.GRAY)
        
        producer.flush()
        producer.close()
        
        print_color(f"\n✓ Successfully sent {len(events)} events to Kafka", Colors.GREEN)
        return True
        
    except Exception as e:
        print_color(f"✗ Failed to send events to Kafka: {e}", Colors.RED)
        return False


def wait_for_processing(api_url: str, expected_count: int, max_wait: int = 60):
    """
    Wait for events to be processed.
    
    Args:
        api_url: API base URL
        expected_count: Number of predictions expected
        max_wait: Maximum wait time in seconds
    """
    print_color(f"\nWaiting for precheck processor to process events...", Colors.YELLOW)
    print_color(f"(max wait: {max_wait} seconds)\n", Colors.GRAY)
    
    start_time = time.time()
    last_count = 0
    
    while time.time() - start_time < max_wait:
        try:
            resp = requests.get(f"{api_url}/api/predictions", params={'limit': 100}, timeout=10)
            if resp.ok:
                predictions = resp.json()
                current_count = len(predictions)
                
                if current_count != last_count:
                    print_color(f"  Predictions found: {current_count}/{expected_count}", Colors.CYAN)
                    last_count = current_count
                
                if current_count >= expected_count:
                    print_color(f"\n✓ All events processed!", Colors.GREEN)
                    return
        except:
            pass
        
        time.sleep(2)
    
    print_color(f"\n⚠ Timeout reached. Found {last_count} predictions.", Colors.YELLOW)


def analyze_predictions(api_url: str):
    """
    Analyze and display prediction results.
    
    Args:
        api_url: API base URL
    """
    print_header("STEP 2: Analyzing AI Predictions")
    
    try:
        resp = requests.get(f"{api_url}/api/predictions", params={'limit': 100}, timeout=10)
        predictions = resp.json()
        
        # Group by decision
        by_decision = {}
        by_ingredient = {}
        
        for pred in predictions:
            decision = pred.get('decision', 'UNKNOWN')
            ingredient = pred.get('ingredient', 'UNKNOWN')
            
            by_decision[decision] = by_decision.get(decision, [])
            by_decision[decision].append(pred)
            
            by_ingredient[ingredient] = by_ingredient.get(ingredient, [])
            by_ingredient[ingredient].append(pred)
        
        # Display summary
        print_color("Prediction Summary:", Colors.WHITE)
        print_color(f"  Total Predictions: {len(predictions)}\n", Colors.GRAY)
        
        print_color("By Decision Type:", Colors.WHITE)
        for decision, preds in sorted(by_decision.items()):
            count = len(preds)
            color = Colors.GREEN if decision == 'AUTO_APPROVE' else \
                   Colors.RED if decision == 'AUTO_REJECT' else \
                   Colors.YELLOW
            print_color(f"  {decision}: {count}", color)
        
        print_color("\nBy Ingredient:", Colors.WHITE)
        for ingredient, preds in sorted(by_ingredient.items()):
            print_color(f"  {ingredient}: {len(preds)} predictions", Colors.GRAY)
        
        # Show detailed sample
        print_color("\n" + "-" * 80, Colors.GRAY)
        print_color("Sample Predictions (first 5):", Colors.WHITE)
        print_color("-" * 80, Colors.GRAY)
        
        for idx, pred in enumerate(predictions[:5], 1):
            print(f"\n[{idx}] Prediction ID: {Colors.YELLOW}{pred['prediction_id'][:12]}...{Colors.END}")
            print(f"    Ingredient:   {pred['ingredient']}")
            print(f"    Precheck:     {pred['precheck_name']}")
            print(f"    Error Code:   {pred.get('error_code', 'N/A')}")
            
            decision = pred['decision']
            decision_color = Colors.GREEN if decision == 'AUTO_APPROVE' else \
                           Colors.RED if decision == 'AUTO_REJECT' else Colors.YELLOW
            print(f"    Decision:     {decision_color}{decision}{Colors.END}")
            print(f"    Confidence:   {pred['confidence']:.2%}")
            print(f"    Risk Level:   {pred.get('risk_level', 'N/A')}")
            
        return by_decision, by_ingredient
        
    except Exception as e:
        print_color(f"✗ Failed to analyze predictions: {e}", Colors.RED)
        return {}, {}


def demonstrate_human_feedback(api_url: str, by_decision: Dict[str, List]):
    """
    Demonstrate human feedback submission for different decision types.
    Focus on scenarios where AI cannot predict (unknown errors).
    
    Args:
        api_url: API base URL
        by_decision: Predictions grouped by decision
    """
    print_header("STEP 3: Teaching AI New Patterns - Human Expert Training")
    
    print_color("AI LEARNING SCENARIO: Unknown Error Patterns", Colors.CYAN)
    print_color("=" * 80, Colors.GRAY)
    print_color("The AI has encountered errors it has NEVER seen before.", Colors.YELLOW)
    print_color("Without training data, it delegates to human experts for guidance.\n", Colors.GRAY)
    
    print_color("Scenario 1: TRAINING AI ON NEW TECHNOLOGY (Unknown Errors)", Colors.CYAN)
    print_color("-" * 80 + "\n", Colors.GRAY)
    
    # Focus on REQUIRE_MANUAL_REVIEW - these are cases AI couldn't confidently predict
    manual_reviews = by_decision.get('REQUIRE_MANUAL_REVIEW', [])
    
    if manual_reviews:
        print_color(f"Found {len(manual_reviews)} predictions requiring human expertise\n", Colors.YELLOW)
        
        # Train AI on unknown errors
        for idx, pred in enumerate(manual_reviews[:4], 1):  # Train on first 4 unknown cases
            prediction_id = pred['prediction_id']
            ingredient = pred['ingredient']
            error_code = pred.get('error_code', 'N/A')
            confidence = pred.get('confidence', 0)
            
            print_color(f"[{idx}] NEW TECHNOLOGY: {ingredient}", Colors.WHITE)
            print_color(f"    Error Code:      {error_code}", Colors.GRAY)
            print_color(f"    Precheck:        {pred['precheck_name']}", Colors.GRAY)
            print_color(f"    AI Status:       CANNOT PREDICT (confidence: {confidence:.2%})", Colors.YELLOW)
            print_color(f"    AI Action:       DELEGATED TO HUMAN EXPERT", Colors.YELLOW)
            
            # Simulate human expert making decision based on the ingredient type
            if 'NEURAL_PROCESSOR' in ingredient or 'QUANTUM' in ingredient:
                human_decision = "AUTO_APPROVE"
                reasoning = "Approved after hardware team validation - known experimental issue"
                decision_color = Colors.GREEN
            elif 'HOLOGRAPHIC' in ingredient:
                human_decision = "AUTO_REJECT"
                reasoning = "Rejected - prototype not ready for production"
                decision_color = Colors.RED
            else:
                human_decision = "AUTO_APPROVE"
                reasoning = "Approved after expert review - error is non-critical"
                decision_color = Colors.GREEN
            
            print_color(f"    Human Expert:    {human_decision}", decision_color)
            print_color(f"    Reasoning:       {reasoning}", Colors.GRAY)
            
            feedback = {
                "prediction_id": prediction_id,
                "human_decision": human_decision,
                "user": "hardware.expert@intel.com",
                "notes": f"TRAINING: {reasoning} | Error: {error_code}"
            }
            
            try:
                resp = requests.post(
                    f"{api_url}/api/feedback",
                    json=feedback,
                    headers={"Content-Type": "application/json"},
                    timeout=10
                )
                
                if resp.ok:
                    print_color(f"    ✓ AI LEARNED: New pattern trained for {ingredient}\n", Colors.GREEN)
                else:
                    print_color(f"    ✗ Training failed: {resp.text}\n", Colors.RED)
            except Exception as e:
                print_color(f"    ✗ Error: {e}\n", Colors.RED)
            
            time.sleep(0.5)  # Pause for readability
    
    print_color("\nScenario 2: REINFORCING CORRECT AI DECISIONS", Colors.CYAN)
    print_color("-" * 80 + "\n", Colors.GRAY)
    
    auto_approves = by_decision.get('AUTO_APPROVE', [])
    
    if auto_approves:
        pred = auto_approves[0]
        prediction_id = pred['prediction_id']
        ingredient = pred['ingredient']
        
        print_color(f"[1] Known Pattern: {ingredient}", Colors.WHITE)
        print_color(f"    AI Decision:     AUTO_APPROVE (confidence: {pred['confidence']:.2%})", Colors.GREEN)
        print_color(f"    Human Review:    CONFIRMED - AI is correct", Colors.GREEN)
        
        feedback = {
            "prediction_id": prediction_id,
            "human_decision": "AUTO_APPROVE",
            "user": "demo.reviewer@intel.com",
            "notes": "REINFORCEMENT: AI decision validated by expert"
        }
        
        try:
            resp = requests.post(f"{api_url}/api/feedback", json=feedback, timeout=10)
            if resp.ok:
                print_color(f"    ✓ Positive reinforcement sent to AI\n", Colors.GREEN)
        except:
            pass
    
    # Show auto-rejects if any
    auto_rejects = by_decision.get('AUTO_REJECT', [])
    if auto_rejects:
        print_color("\nScenario 3: CORRECTING AI OVER-CAUTION", Colors.CYAN)
        print_color("-" * 80 + "\n", Colors.GRAY)
        
        pred = auto_rejects[0]
        prediction_id = pred['prediction_id']
        
        print_color(f"[1] Reviewing: {pred['ingredient']}", Colors.WHITE)
        print_color(f"    AI Decision:     AUTO_REJECT (too cautious)", Colors.RED)
        print_color(f"    Human Override:  AUTO_APPROVE (false positive)", Colors.GREEN)
        
        feedback = {
            "prediction_id": prediction_id,
            "human_decision": "AUTO_APPROVE",
            "user": "senior.engineer@intel.com",
            "notes": "CORRECTION: AI was too cautious - error is acceptable"
        }
        
        try:
            resp = requests.post(f"{api_url}/api/feedback", json=feedback, timeout=10)
            if resp.ok:
                print_color(f"    ✓ Correction learned by AI\n", Colors.GREEN)
        except:
            pass



def verify_ai_learning(api_url: str, ai_engine_url: str):
    """
    Verify AI has received and processed training feedback.
    
    Args:
        api_url: Precheck API URL
        ai_engine_url: AI Engine URL
    """
    print_header("STEP 4: Verifying AI Learning & Training Stats")
    
    # Check precheck processor stats
    try:
        resp = requests.get(f"{api_url}/api/statistics", timeout=10)
        if resp.ok:
            stats = resp.json()
            
            print_color("Precheck Processor Statistics:", Colors.WHITE)
            print_color(f"  Events Processed:      {stats.get('total_events_processed', 0)}", Colors.GRAY)
            print_color(f"  Predictions Made:      {stats.get('predictions_succeeded', 0)}", Colors.GRAY)
            print_color(f"  Feedbacks Submitted:   {stats.get('training_feedbacks_submitted', 0)}", Colors.CYAN)
            print_color(f"  Predictions Accepted:  {stats.get('predictions_accepted', 0)}", Colors.GREEN)
            print_color(f"  Predictions Rejected:  {stats.get('predictions_rejected', 0)}", Colors.RED)
            print_color(f"  Predictions Modified:  {stats.get('predictions_modified', 0)}", Colors.YELLOW)
    except Exception as e:
        print_color(f"⚠ Could not fetch processor stats: {e}", Colors.YELLOW)
    
    # Check AI Engine learning stats
    print()
    try:
        resp = requests.get(f"{ai_engine_url}/api/v1/stats", timeout=10)
        if resp.ok:
            ai_stats = resp.json()
            learning = ai_stats.get('learning', {})
            engine = ai_stats.get('engine', {})
            
            print_color("AI Engine Learning Statistics:", Colors.WHITE)
            print_color(f"  Model Version:         {engine.get('model_version', 'N/A')}", Colors.GRAY)
            print_color(f"  Total Predictions:     {engine.get('total_predictions', 0)}", Colors.GRAY)
            print_color(f"  Learning Events:       {learning.get('total_learning_events', 0)}", Colors.CYAN)
            print_color(f"  Domains Encountered:   {learning.get('domains_encountered', 0)}", Colors.GRAY)
            print_color(f"  Patterns Discovered:   {learning.get('total_patterns', 0)}", Colors.GRAY)
            
            if learning.get('domain_expertise'):
                print_color("\n  Domain Expertise:", Colors.WHITE)
                for domain, expertise in learning['domain_expertise'].items():
                    print_color(f"    {domain}: {expertise:.2f}", Colors.GRAY)
    except Exception as e:
        print_color(f"⚠ Could not fetch AI Engine stats: {e}", Colors.YELLOW)


def main():
    parser = argparse.ArgumentParser(
        description="Full Precheck Processor Workflow Demonstration",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--api-url',
        default=os.getenv('API_URL', 'http://10.39.135.68:30374'),
        help='Precheck Processor API URL'
    )
    
    parser.add_argument(
        '--ai-engine-url',
        default=os.getenv('AI_ENGINE_URL', 'http://10.39.135.68:31448'),
        help='AI Engine URL'
    )
    
    parser.add_argument(
        '--kafka-servers',
        default=os.getenv('KAFKA_BOOTSTRAP_SERVERS', '10.69.17.132:31150'),
        help='Kafka bootstrap servers'
    )
    
    parser.add_argument(
        '--kafka-topic',
        default=os.getenv('KAFKA_TOPIC', 'platformci_precheck_raw_results'),
        help='Kafka topic name'
    )
    
    parser.add_argument(
        '--skip-kafka',
        action='store_true',
        help='Skip Kafka event generation (use existing predictions)'
    )
    
    args = parser.parse_args()
    
    print_header("PRECHECK PROCESSOR - FULL AI WORKFLOW DEMONSTRATION", 80)
    
    print_header("DEMONSTRATION FOCUS: AI Learning from Unknown Patterns", 80)
    print_color("=" * 80 + "\n", Colors.GRAY)
    
    print_color("This demo will showcase:", Colors.WHITE)
    print_color("  1. Generate 7 events mixing KNOWN and UNKNOWN patterns", Colors.YELLOW)
    print_color("  2. AI confidently predicts known patterns (high confidence)", Colors.GREEN)
    print_color("  3. AI delegates unknown patterns to experts (low confidence)", Colors.YELLOW)
    print_color("  4. Human experts teach AI about new technologies", Colors.GREEN)
    print_color("  5. Verify AI learns and improves over time\n", Colors.CYAN)
    
    print_color("Event Mix (Known -> Unknown):", Colors.WHITE)
    print_color("  * GFX (S3)            - KNOWN: Low severity, AI approves", Colors.GREEN)
    print_color("  * NEURAL_PROCESSOR    - PARTIAL: New ingredient, standard error", Colors.YELLOW)
    print_color("  * QUANTUM_ACCELERATOR - UNKNOWN: Exotic error, AI uncertain", Colors.RED)
    print_color("  * AI_ACCELERATOR      - PARTIAL: Mixed signals, needs review", Colors.YELLOW)
    print_color("  * OpenVino            - ORG RULE: Policy forces manual review", Colors.YELLOW)
    print_color("  * HOLOGRAPHIC_DISPLAY - UNKNOWN: Futuristic tech, low confidence", Colors.RED)
    print_color("  * WIFI (S1)           - KNOWN: Security issue, AI rejects\n", Colors.RED)
    
    print_color("Configuration:", Colors.YELLOW)
    print_color(f"  API URL:        {args.api_url}", Colors.GRAY)
    print_color(f"  AI Engine URL:  {args.ai_engine_url}", Colors.GRAY)
    print_color(f"  Kafka Servers:  {args.kafka_servers}", Colors.GRAY)
    print_color(f"  Kafka Topic:    {args.kafka_topic}", Colors.GRAY)
    
    input("\nPress Enter to start the demonstration...")
    
    # Step 1: Generate and send events
    if not args.skip_kafka:
        print_header("STEP 1: Generating & Sending Precheck Events to Kafka")
        
        events = generate_sample_events()
        
        print_color(f"Generated {len(events)} sample events covering:", Colors.WHITE)
        for idx, event in enumerate(events, 1):
            ingredient = event['ingredient']
            severity = event['precheck_raw_result'][0]['severity']
            precheck = event['precheck_raw_result'][0]['precheck_name']
            print_color(f"  [{idx}] {ingredient:12} - {precheck:15} (Severity: {severity})", Colors.GRAY)
        
        print()
        
        kafka_config = {
            'bootstrap_servers': args.kafka_servers,
            'topic': args.kafka_topic
        }
        
        if send_to_kafka(events, kafka_config):
            wait_for_processing(args.api_url, len(events) * 2)  # May have more error codes
    else:
        print_color("\nSkipping Kafka event generation (using existing predictions)", Colors.YELLOW)
    
    # Step 2: Analyze predictions
    by_decision, by_ingredient = analyze_predictions(args.api_url)
    
    # Step 3: Demonstrate human feedback
    if by_decision:
        demonstrate_human_feedback(args.api_url, by_decision)
    
    # Step 4: Verify AI learning
    verify_ai_learning(args.api_url, args.ai_engine_url)
    
    # Final summary
    print_header("DEMONSTRATION COMPLETE", 80)
    
    print_color("✓ Successfully demonstrated:", Colors.GREEN)
    print_color("  • Event generation and Kafka processing", Colors.GRAY)
    print_color("  • AI-powered prediction with multiple outcomes", Colors.GRAY)
    print_color("  • Human feedback submission for AI training", Colors.GRAY)
    print_color("  • Real-time learning statistics tracking\n", Colors.GRAY)
    
    print_color("Next Steps:", Colors.YELLOW)
    print_color("  1. Review predictions in MongoDB:", Colors.GRAY)
    print_color("     db.predictions.find({}).sort({created_at: -1}).limit(10)", Colors.WHITE)
    print_color("\n  2. Check training feedback:", Colors.GRAY)
    print_color("     db.training_feedback.find({}).sort({created_at: -1}).limit(10)", Colors.WHITE)
    print_color("\n  3. Monitor AI learning progress:", Colors.GRAY)
    print_color(f"     curl {args.ai_engine_url}/api/v1/stats", Colors.WHITE)
    print_color("\n  4. Review more predictions via API:", Colors.GRAY)
    print_color(f"     curl {args.api_url}/api/predictions?limit=20\n", Colors.WHITE)


if __name__ == '__main__':
    main()
