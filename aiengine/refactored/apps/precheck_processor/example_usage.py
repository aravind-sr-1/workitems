"""Example script demonstrating how to use the Precheck Processor."""

import time
import requests
from app import PrecheckProcessor


def example_usage():
    """Example of using the Precheck Processor with FastAPI."""
    
    # Initialize processor (reads from .env file or environment variables)
    processor = PrecheckProcessor()
    
    # Or specify a custom .env file
    # processor = PrecheckProcessor(env_file='/path/to/custom.env')
    
    print("Precheck Processor initialized")
    print("=" * 60)
    
    # Start Kafka consumer in background thread
    processor.start_kafka_consumer()
    
    print("Kafka consumer started in background")
    print("FastAPI server would normally run on main thread")
    print("For this example, we'll query the API endpoints")
    print("=" * 60)
    
    # Note: In production, you would run:
    # processor.start()  # This starts both Kafka consumer and FastAPI server
    
    # For this example, we'll simulate API usage
    api_base_url = "http://localhost:8080"
    
    try:
        # Monitor statistics every 30 seconds
        while True:
            time.sleep(30)
            
            # Query statistics via API
            try:
                response = requests.get(f"{api_base_url}/api/statistics")
                if response.status_code == 200:
                    stats = response.json()
                    print("\n" + "=" * 60)
                    print("CURRENT STATISTICS (via API)")
                    print("=" * 60)
                    print(f"Events Processed: {stats['total_events_processed']}")
                    print(f"Failures Analyzed: {stats['total_failures_analyzed']}")
                    print(f"Predictions Requested: {stats['predictions_requested']}")
                    print(f"Predictions Succeeded: {stats['predictions_succeeded']}")
                    print(f"Predictions Failed: {stats['predictions_failed']}")
                    print(f"Average Confidence: {stats['avg_confidence']:.2%}")
                    print(f"Success Rate: {stats['success_rate']:.2%}")
                    print("=" * 60)
            except Exception as e:
                print(f"Could not query API: {e}")
                print("Make sure FastAPI server is running on port 8080")
    
    except KeyboardInterrupt:
        print("\nShutting down...")
        processor.shutdown()


def example_human_feedback():
    """Example of submitting human feedback via REST API."""
    
    api_base_url = "http://localhost:8080"
    
    # Example 1: Get predictions needing review
    print("Fetching predictions needing review...")
    response = requests.get(f"{api_base_url}/api/predictions?no_feedback=true&limit=10")
    
    if response.status_code == 200:
        predictions = response.json()
        print(f"Found {len(predictions)} predictions needing feedback")
        
        for pred in predictions[:3]:  # Show first 3
            print(f"\nPrediction ID: {pred['prediction_id']}")
            print(f"  Precheck: {pred['precheck_name']}")
            print(f"  Ingredient: {pred['ingredient']}")
            print(f"  AI Decision: {pred['decision']}")
            print(f"  Confidence: {pred['confidence']:.2%}")
    
    # Example 2: Submit feedback via API
    print("\n" + "=" * 60)
    print("Submitting human feedback via API...")
    
    feedback_data = {
        "prediction_id": "550e8400-e29b-41d4-a716-446655440000",
        "human_decision": "AUTO_APPROVE",
        "user": "john.doe@intel.com",
        "notes": "Reviewed the error - it's a known non-blocking issue for this milestone"
    }
    
    response = requests.post(
        f"{api_base_url}/api/feedback",
        json=feedback_data
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"Feedback submitted: {result['message']}")
    else:
        print(f"Failed to submit feedback: {response.text}")
    
    # Example 3: Submit rejection feedback
    print("\n" + "=" * 60)
    print("Submitting rejection feedback...")
    
    rejection_data = {
        "prediction_id": "550e8400-e29b-41d4-a716-446655440001",
        "human_decision": "AUTO_REJECT",
        "user": "jane.smith@intel.com",
        "notes": "This error is critical and blocks the release"
    }
    
    response = requests.post(
        f"{api_base_url}/api/feedback",
        json=rejection_data
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"Rejection feedback submitted: {result['message']}")


def example_query_predictions():
    """Example of querying predictions via API."""
    
    api_base_url = "http://localhost:8080"
    
    # Example 1: Get predictions requiring manual review
    print("Fetching predictions requiring manual review...")
    response = requests.get(f"{api_base_url}/api/predictions?needs_review=true&limit=20")
    
    if response.status_code == 200:
        predictions = response.json()
        print(f"Found {len(predictions)} predictions needing manual review")
        for pred in predictions[:5]:
            print(f"  - {pred['precheck_name']}: {pred['error_code']} (confidence: {pred['confidence']:.2%})")
    
    # Example 2: Get predictions for specific ingredient
    print("\nFetching predictions for GFX ingredient...")
    response = requests.get(f"{api_base_url}/api/predictions?ingredient=GFX&limit=10")
    
    if response.status_code == 200:
        predictions = response.json()
        print(f"Found {len(predictions)} predictions for GFX")
    
    # Example 3: Get specific prediction details
    prediction_id = "550e8400-e29b-41d4-a716-446655440000"
    print(f"\nFetching prediction {prediction_id}...")
    response = requests.get(f"{api_base_url}/api/predictions/{prediction_id}")
    
    if response.status_code == 200:
        prediction = response.json()
        print(f"Prediction Details:")
        print(f"  Event GUID: {prediction['event_guid']}")
        print(f"  Precheck: {prediction['precheck_name']}")
        print(f"  Decision: {prediction['decision']}")
        print(f"  Confidence: {prediction['confidence']:.2%}")
        print(f"  Explanation: {prediction['explanation']}")
        print(f"  Risk Level: {prediction['risk_level']}")


def example_query_events():
    """Example of querying processed events via API."""
    
    api_base_url = "http://localhost:8080"
    
    # Example 1: Get recent events
    print("Fetching recent events...")
    response = requests.get(f"{api_base_url}/api/events?limit=10")
    
    if response.status_code == 200:
        events = response.json()
        print(f"Found {len(events)} recent events")
        for event in events[:5]:
            print(f"  - {event['ingredient']}: {event['precheck_name']} = {event['result']}")
    
    # Example 2: Get specific event with predictions
    event_guid = "event-123"
    print(f"\nFetching event {event_guid} with predictions...")
    response = requests.get(f"{api_base_url}/api/events/{event_guid}")
    
    if response.status_code == 200:
        data = response.json()
        event = data['event']
        predictions = data['predictions']
        print(f"Event: {event['precheck_name']} - {event['result']}")
        print(f"Predictions: {len(predictions)}")
        for pred in predictions:
            print(f"  - {pred['error_code']}: {pred['decision']} ({pred['confidence']:.2%})")


def example_statistics_report():
    """Example of generating a statistics report via API."""
    
    api_base_url = "http://localhost:8080"
    
    # Get current statistics via API
    print("Fetching current statistics...")
    response = requests.get(f"{api_base_url}/api/statistics")
    
    if response.status_code == 200:
        stats = response.json()
        print("\n" + "=" * 60)
        print("CURRENT STATISTICS")
        print("=" * 60)
        print(f"Total Events Processed: {stats['total_events_processed']}")
        print(f"Total Failures Analyzed: {stats['total_failures_analyzed']}")
        print(f"Predictions Requested: {stats['predictions_requested']}")
        print(f"Predictions Succeeded: {stats['predictions_succeeded']}")
        print(f"Training Feedbacks: {stats['training_feedbacks_submitted']}")
        print(f"Org Decisions Applied: {stats['org_decisions_applied']}")
        print(f"Manual Reviews Required: {stats['manual_reviews_required']}")
        print(f"Average Confidence: {stats['avg_confidence']:.2%}")
        print(f"Success Rate: {stats['success_rate']:.2%}")
        print("\nBy Ingredient:")
        for ingredient, count in stats['by_ingredient'].items():
            print(f"  {ingredient}: {count}")
        print("\nBy Decision:")
        for decision, count in stats['by_decision'].items():
            print(f"  {decision}: {count}")
        print("=" * 60)
    
    # Get historical statistics
    print("\nFetching historical statistics...")
    response = requests.get(f"{api_base_url}/api/statistics/history?limit=5")
    
    if response.status_code == 200:
        history = response.json()
        print(f"Found {len(history)} historical records")
        for i, stats in enumerate(history, 1):
            print(f"\n{i}. Stats Snapshot")
            print(f"   Events: {stats['total_events_processed']}")
            print(f"   Success Rate: {stats['success_rate']:.2%}")
            print(f"   Avg Confidence: {stats['avg_confidence']:.2%}")


def example_complete_workflow():
    """Example of complete human review workflow via API."""
    
    api_base_url = "http://localhost:8080"
    
    print("COMPLETE HUMAN REVIEW WORKFLOW")
    print("=" * 60)
    
    # Step 1: Get predictions needing review
    print("\nStep 1: Fetching predictions needing review...")
    response = requests.get(f"{api_base_url}/api/predictions?no_feedback=true&limit=5")
    
    if response.status_code != 200:
        print("Failed to fetch predictions")
        return
    
    predictions = response.json()
    print(f"Found {len(predictions)} predictions needing review")
    
    if not predictions:
        print("No predictions need review at this time")
        return
    
    # Step 2: Review first prediction
    prediction = predictions[0]
    print(f"\nStep 2: Reviewing prediction {prediction['prediction_id']}")
    print(f"  Precheck: {prediction['precheck_name']}")
    print(f"  Ingredient: {prediction['ingredient']}")
    print(f"  Error Code: {prediction['error_code']}")
    print(f"  AI Decision: {prediction['decision']}")
    print(f"  Confidence: {prediction['confidence']:.2%}")
    print(f"  Explanation: {prediction['explanation']}")
    print(f"  Risk Level: {prediction['risk_level']}")
    
    # Step 3: Get full event context
    print(f"\nStep 3: Getting full event context...")
    response = requests.get(f"{api_base_url}/api/events/{prediction['event_guid']}")
    
    if response.status_code == 200:
        event_data = response.json()
        print(f"  Event Result: {event_data['event']['result']}")
        print(f"  Severity: {event_data['event']['severity']}")
        print(f"  Related Predictions: {event_data['prediction_count']}")
    
    # Step 4: Make human decision and submit feedback
    print(f"\nStep 4: Submitting human decision...")
    
    # Simulate human review decision
    human_decision = "AUTO_APPROVE"  # or "AUTO_REJECT" or "REQUIRE_MANUAL_REVIEW"
    
    feedback_data = {
        "prediction_id": prediction['prediction_id'],
        "human_decision": human_decision,
        "user": "reviewer@intel.com",
        "notes": "Reviewed - known issue, safe to proceed"
    }
    
    response = requests.post(
        f"{api_base_url}/api/feedback",
        json=feedback_data
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Feedback submitted successfully: {result['message']}")
    else:
        print(f"✗ Failed to submit feedback: {response.text}")
    
    print("\n" + "=" * 60)
    print("Workflow complete!")


if __name__ == '__main__':
    print("Precheck Processor Examples")
    print("=" * 60)
    print("\nAvailable examples:")
    print("1. example_usage() - Main processing loop with statistics")
    print("2. example_human_feedback() - Submit feedback via API")
    print("3. example_query_predictions() - Query predictions")
    print("4. example_query_events() - Query processed events")
    print("5. example_statistics_report() - Get statistics")
    print("6. example_complete_workflow() - Complete review workflow")
    print("\nNote: Make sure the FastAPI server is running on port 8080")
    print("      Start it with: python app.py")
    print("=" * 60)
    
    # Run the complete workflow example
    try:
        example_complete_workflow()
    except requests.exceptions.ConnectionError:
        print("\n⚠ Could not connect to API server")
        print("  Make sure to start the server first with: python app.py")
    except Exception as e:
        print(f"\n⚠ Error: {e}")
    
    # To run other examples, uncomment:
    # example_human_feedback()
    # example_query_predictions()
    # example_query_events()
    # example_statistics_report()
