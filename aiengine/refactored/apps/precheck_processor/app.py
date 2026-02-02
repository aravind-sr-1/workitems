"""Main application orchestrator for Precheck Processor."""

import logging
import uuid
import threading
import os
from typing import Dict, Any, Optional, List
from datetime import datetime

from config import ConfigLoader, AppConfig
from consumers import PrecheckEventConsumer
from clients import AIEngineClient, MonitoringClient
from models import ProcessedEvent, Prediction, TrainingFeedback, MongoDBHandler
from services import OrgDecisionEngine, StatisticsTracker


logger = logging.getLogger(__name__)


class PrecheckProcessor:
    """
    Main orchestrator for processing precheck events.
    """
    
    def __init__(self, env_file: Optional[str] = None):
        """
        Initialize the precheck processor.
        
        Args:
            env_file: Path to .env file (optional, uses system env vars if not provided)
        """
        # Load configuration
        self.config_loader = ConfigLoader(env_file)
        self.config: AppConfig = self.config_loader.load()
        
        # Initialize components
        self._initialize_logging()
        self._initialize_clients()
        self._initialize_database()
        self._initialize_consumer()
        self._initialize_services()
        
        logger.info("Precheck Processor initialized successfully")
    
    def _initialize_logging(self):
        """Initialize logging configuration."""
        log_level = getattr(logging, self.config.application.log_level, logging.INFO)
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    def _initialize_clients(self):
        """Initialize API clients."""
        ai_config = self.config.services.get('ai_neural_engine')
        self.ai_client = AIEngineClient(
            base_url=ai_config.url,
            timeout=ai_config.timeout
        )
        
        monitoring_config = self.config.services.get('monitoring_service')
        self.monitoring_client = MonitoringClient(
            base_url=monitoring_config.url,
            timeout=monitoring_config.timeout
        )
        
        logger.info("API clients initialized")
    
    def _initialize_database(self):
        """Initialize MongoDB connection."""
        self.db_handler = MongoDBHandler(
            connection_url=self.config.mongodb.url,
            database_name=self.config.mongodb.database,
            collections=self.config.mongodb.collections
        )
        self.db_handler.connect()
        
        logger.info("Database connection established")
    
    def _initialize_consumer(self):
        """Initialize Kafka consumer."""
        kafka_config = self.config.kafka
        self.consumer = PrecheckEventConsumer(
            bootstrap_servers=kafka_config.bootstrap_servers,
            topic=kafka_config.topic,
            group_id=kafka_config.group_id,
            auto_offset_reset=kafka_config.auto_offset_reset,
            enable_auto_commit=kafka_config.enable_auto_commit,
            max_poll_records=kafka_config.max_poll_records,
            session_timeout_ms=kafka_config.session_timeout_ms
        )
        self.consumer.connect()
        
        logger.info("Kafka consumer initialized")
    
    def _initialize_services(self):
        """Initialize internal services."""
        # Organizational decision engine
        if self.config.org_decisions.enabled and self.config.org_rules:
            self.org_engine = OrgDecisionEngine(self.config.org_rules)
            logger.info("Organizational decision engine initialized")
        else:
            self.org_engine = None
            logger.warning("Organizational decision engine disabled")
        
        # Statistics tracker
        if self.config.statistics.enabled:
            self.stats_tracker = StatisticsTracker(
                aggregation_interval_seconds=self.config.statistics.aggregation_interval_seconds
            )
            logger.info("Statistics tracker initialized")
        else:
            self.stats_tracker = None
            logger.warning("Statistics tracker disabled")
    
    def start(self):
        """Start processing events."""
        logger.info("Starting Precheck Processor...")
        
        try:
            self.consumer.consume_events(
                callback=self._process_event,
                max_messages=None  # Run indefinitely
            )
        except KeyboardInterrupt:
            logger.info("Processor stopped by user")
        except Exception as e:
            logger.error(f"Fatal error in processor: {e}", exc_info=True)
            raise
        finally:
            self.shutdown()
    
    def start_kafka_consumer(self):
        """Start Kafka consumer in separate thread."""
        def consumer_thread():
            try:
                logger.info("Kafka consumer thread started")
                self.consumer.consume_events(
                    callback=self._process_event,
                    max_messages=None
                )
            except Exception as e:
                logger.error(f"Error in Kafka consumer thread: {e}", exc_info=True)
        
        thread = threading.Thread(target=consumer_thread, daemon=True, name="KafkaConsumer")
        thread.start()
        logger.info("Kafka consumer started in background thread")
        return thread
    
    def _process_event(self, event: Dict[str, Any]):
        """
        Process a single precheck event.
        
        Args:
            event: Precheck event from Kafka
        """
        event_guid = event.get('message_guid', 'unknown')
        ingredient = event.get('ingredient', 'unknown')
        
        logger.info(f"Processing event {event_guid} for ingredient {ingredient}")
        
        # Track event processing
        if self.stats_tracker:
            self.stats_tracker.record_event_processed(ingredient)
        
        # Extract failed prechecks
        failed_prechecks = self.consumer.get_failed_prechecks(event)
        
        if not failed_prechecks:
            logger.info(f"No failed prechecks in event {event_guid}")
            return
        
        logger.info(f"Found {len(failed_prechecks)} failed precheck(s) in event {event_guid}")
        
        # Process each failed precheck
        for failed_precheck in failed_prechecks:
            self._process_failed_precheck(failed_precheck)
        
        # Check if statistics should be aggregated
        if self.stats_tracker and self.stats_tracker.should_aggregate():
            self._aggregate_statistics()
    
    def _process_failed_precheck(self, failed_precheck: Dict[str, Any]):
        """
        Process a single failed precheck.
        
        Args:
            failed_precheck: Failed precheck data
        """
        precheck_name = failed_precheck['precheck_name']
        ingredient = failed_precheck['ingredient']
        severity = failed_precheck['severity']
        
        logger.info(f"Analyzing {precheck_name} failure for {ingredient} (severity: {severity})")
        
        # Track failure analysis
        if self.stats_tracker:
            self.stats_tracker.record_failure_analyzed(precheck_name, severity)
        
        # Process each error code
        error_codes = failed_precheck.get('error_codes', [])
        
        for error_code_data in error_codes:
            self._process_error_code(failed_precheck, error_code_data)
    
    def _process_error_code(
        self,
        failed_precheck: Dict[str, Any],
        error_code_data: Dict[str, Any]
    ):
        """
        Process a single error code.
        
        Args:
            failed_precheck: Failed precheck data
            error_code_data: Error code details
        """
        event_guid = failed_precheck['event_guid']
        precheck_name = failed_precheck['precheck_name']
        ingredient = failed_precheck['ingredient']
        severity = failed_precheck['severity']
        
        error_code = error_code_data.get('error', '')
        description = error_code_data.get('description', '')
        message = error_code_data.get('message', '')
        file_path = error_code_data.get('file', '')
        
        logger.debug(f"Processing error code {error_code} for {precheck_name}")
        
        # Get AI prediction
        if self.stats_tracker:
            self.stats_tracker.record_prediction_requested()
        
        ai_prediction = self.ai_client.predict(
            error_code=error_code,
            severity=severity,
            description=description,
            message=message,
            file_path=file_path,
            precheck_name=precheck_name,
            ingredient=ingredient
        )
        
        # Check if prediction was successful
        if ai_prediction.get('metadata', {}).get('fallback', False):
            if self.stats_tracker:
                self.stats_tracker.record_prediction_failed()
            
            # Notify monitoring about AI failure
            self.monitoring_client.notify_failure(
                failure_type='ai_prediction_failed',
                error_message=ai_prediction.get('explanation', 'Unknown error'),
                context={
                    'event_guid': event_guid,
                    'precheck_name': precheck_name,
                    'ingredient': ingredient,
                    'error_code': error_code
                }
            )
        else:
            if self.stats_tracker:
                self.stats_tracker.record_prediction_succeeded(
                    decision=ai_prediction['decision'],
                    confidence=ai_prediction['confidence']
                )
        
        # Get organizational decision if enabled
        org_decision = None
        if self.org_engine:
            org_decision = self.org_engine.get_org_decision(
                ingredient=ingredient,
                precheck_name=precheck_name,
                organization='intel',  # This could be configurable
                severity=severity
            )
            
            if org_decision:
                if self.stats_tracker:
                    self.stats_tracker.record_org_decision_applied()
                
                logger.info(f"Org decision applied for {precheck_name}: {org_decision.get('auto_decision')}")
        
        # Determine final decision
        final_decision = self._determine_final_decision(ai_prediction, org_decision)
        
        if final_decision == 'REQUIRE_MANUAL_REVIEW':
            if self.stats_tracker:
                self.stats_tracker.record_manual_review_required()
        
        # Create prediction record
        prediction_id = str(uuid.uuid4())
        prediction = Prediction(
            prediction_id=prediction_id,
            event_guid=event_guid,
            precheck_name=precheck_name,
            ingredient=ingredient,
            error_code=error_code,
            severity=severity,
            decision=ai_prediction['decision'],
            confidence=ai_prediction['confidence'],
            explanation=ai_prediction['explanation'],
            risk_level=ai_prediction['risk_level'],
            risk_score=ai_prediction['risk_score'],
            metadata=ai_prediction.get('metadata', {}),
            created_at=datetime.utcnow(),
            org_decision=org_decision
        )
        
        # Save prediction to database
        self.db_handler.save_prediction(prediction.to_dict())
        
        # Create processed event record
        processed_event = ProcessedEvent(
            event_guid=event_guid,
            task_guid=failed_precheck['task_guid'],
            ingredient=ingredient,
            version=failed_precheck['version'],
            precheck_name=precheck_name,
            result=failed_precheck['result'],
            severity=severity,
            error_codes=[error_code_data],
            message=failed_precheck['message'],
            processed_at=datetime.utcnow(),
            prediction_id=prediction_id,
            ai_decision=ai_prediction['decision'],
            org_decision=org_decision,
            final_decision=final_decision,
            confidence=ai_prediction['confidence']
        )
        
        # Save processed event to database
        self.db_handler.save_processed_event(processed_event.to_dict())
        
        # Send notification to monitoring service
        self.monitoring_client.notify_prediction_result(
            event_guid=event_guid,
            precheck_name=precheck_name,
            ingredient=ingredient,
            ai_decision=ai_prediction['decision'],
            confidence=ai_prediction['confidence'],
            org_decision=org_decision
        )
        
        logger.info(
            f"Completed processing error code {error_code} - "
            f"AI: {ai_prediction['decision']} ({ai_prediction['confidence']:.2%}), "
            f"Final: {final_decision}"
        )
    
    def _determine_final_decision(
        self,
        ai_prediction: Dict[str, Any],
        org_decision: Optional[Dict[str, Any]]
    ) -> str:
        """
        Determine the final decision based on AI and org decisions.
        
        Args:
            ai_prediction: AI prediction result
            org_decision: Organizational decision (if any)
            
        Returns:
            Final decision string
        """
        ai_decision = ai_prediction['decision']
        
        # If no org decision, use AI decision
        if not org_decision:
            return ai_decision
        
        # Check if org decision should override
        if self.org_engine and self.org_engine.should_apply_org_decision(ai_decision, org_decision):
            org_auto_decision = org_decision.get('auto_decision', 'manual_review')
            
            # Map org decision to standard format
            decision_map = {
                'approve': 'AUTO_APPROVE',
                'reject': 'AUTO_REJECT',
                'manual_review': 'REQUIRE_MANUAL_REVIEW',
                'approve_with_comment': 'AUTO_APPROVE'
            }
            
            return decision_map.get(org_auto_decision, 'REQUIRE_MANUAL_REVIEW')
        
        return ai_decision
    
    def submit_human_feedback(
        self,
        prediction_id: str,
        human_decision: str,
        user: Optional[str] = None,
        notes: Optional[str] = None
    ):
        """
        Submit human feedback for a prediction.
        
        Args:
            prediction_id: ID of the prediction
            human_decision: Human decision
            user: User who made the decision
            notes: Additional notes
        """
        # Get prediction from database
        prediction_data = self.db_handler.get_prediction_by_id(prediction_id)
        
        if not prediction_data:
            logger.error(f"Prediction not found: {prediction_id}")
            return
        
        ai_decision = prediction_data['decision']
        
        # Determine feedback type
        if ai_decision == human_decision:
            feedback_type = 'accepted'
            if self.stats_tracker:
                self.stats_tracker.record_prediction_accepted()
        elif human_decision == 'REQUIRE_MANUAL_REVIEW':
            feedback_type = 'rejected'
            if self.stats_tracker:
                self.stats_tracker.record_prediction_rejected()
        else:
            feedback_type = 'modified'
            if self.stats_tracker:
                self.stats_tracker.record_prediction_modified()
        
        # Create training feedback
        feedback_id = str(uuid.uuid4())
        feedback = TrainingFeedback(
            feedback_id=feedback_id,
            prediction_id=prediction_id,
            event_guid=prediction_data['event_guid'],
            precheck_name=prediction_data['precheck_name'],
            ingredient=prediction_data['ingredient'],
            predicted_decision=ai_decision,
            actual_decision=human_decision,
            feedback_type=feedback_type,
            confidence=prediction_data['confidence'],
            user=user,
            notes=notes,
            metadata={
                'error_code': prediction_data['error_code'],
                'severity': prediction_data['severity']
            }
        )
        
        # Save feedback to database
        self.db_handler.save_training_feedback(feedback.to_dict())
        
        # Prepare metadata for AI engine
        ai_metadata = {
            'error_code': prediction_data['error_code'],
            'severity': prediction_data['severity'],
            'ingredient': prediction_data['ingredient'],
            'precheck_name': prediction_data['precheck_name'],
            'predicted_decision': ai_decision,
            'confidence': prediction_data['confidence'],
            'risk_score': prediction_data.get('risk_score', 0.0),
            'user': user
        }
        
        # Submit to AI engine for training
        success = self.ai_client.submit_training_feedback(
            prediction_id=prediction_id,
            actual_decision=human_decision,
            feedback_type=feedback_type,
            metadata=ai_metadata
        )
        
        if success:
            self.db_handler.mark_feedback_submitted(feedback_id)
            
            # Update prediction with human feedback
            self.db_handler.update_prediction_with_feedback(
                prediction_id=prediction_id,
                human_feedback={
                    'decision': human_decision,
                    'feedback_type': feedback_type,
                    'user': user,
                    'notes': notes,
                    'submitted_at': datetime.utcnow().isoformat()
                }
            )
            
            if self.stats_tracker:
                self.stats_tracker.record_training_feedback_submitted()
            
            logger.info(f"Training feedback submitted for prediction {prediction_id}")
        else:
            logger.error(f"Failed to submit training feedback for prediction {prediction_id}")
    
    def _aggregate_statistics(self):
        """Aggregate and save statistics."""
        if not self.stats_tracker:
            return
        
        logger.info("Aggregating statistics...")
        
        # Get current statistics
        stats = self.stats_tracker.get_and_reset_statistics()
        
        # Save to database
        self.db_handler.save_statistics(stats)
        
        # Send to monitoring service
        self.monitoring_client.send_metrics(stats)
        
        # Log summary
        logger.info(
            f"Statistics aggregated - Events: {stats['total_events_processed']}, "
            f"Predictions: {stats['predictions_succeeded']}, "
            f"Success Rate: {stats['success_rate']:.2%}"
        )
    
    def shutdown(self):
        """Shutdown the processor and cleanup resources."""
        logger.info("Shutting down Precheck Processor...")
        
        if self.stats_tracker and self.stats_tracker.enabled:
            # Save final statistics
            try:
                self._aggregate_statistics()
            except Exception as e:
                logger.error(f"Failed to save final statistics: {e}")
        
        logger.info("Processor shutdown complete")


def main():
    """Main entry point - starts both Kafka consumer and FastAPI server."""
    import uvicorn
    from api import create_api_app
    
    # Initialize processor
    processor = PrecheckProcessor()
    
    # Start Kafka consumer in background thread
    processor.start_kafka_consumer()
    
    # Create FastAPI app
    api_app = create_api_app(processor)
    
    # Get API configuration from environment
    api_host = os.getenv('API_HOST', '0.0.0.0')
    api_port = int(os.getenv('API_PORT', '8080'))
    
    logger.info(f"Starting FastAPI server on {api_host}:{api_port}")
    
    # Start FastAPI server (this will block)
    try:
        uvicorn.run(
            api_app,
            host=api_host,
            port=api_port,
            log_level="info"
        )
    except KeyboardInterrupt:
        logger.info("Application stopped by user")
    finally:
        processor.shutdown()


if __name__ == '__main__':
    main()
