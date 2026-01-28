"""Kafka consumer for precheck events."""

import json
import logging
from typing import Callable, Dict, Any, Optional
from kafka import KafkaConsumer
from kafka.errors import KafkaError


logger = logging.getLogger(__name__)


class PrecheckEventConsumer:
    """
    Kafka consumer for precheck events.
    """
    
    def __init__(
        self,
        bootstrap_servers: str,
        topic: str,
        group_id: str,
        auto_offset_reset: str = 'earliest',
        enable_auto_commit: bool = False,
        max_poll_records: int = 10,
        session_timeout_ms: int = 30000
    ):
        """
        Initialize Kafka consumer.
        
        Args:
            bootstrap_servers: Kafka bootstrap servers
            topic: Topic to consume from
            group_id: Consumer group ID
            auto_offset_reset: Where to start reading when no offset
            enable_auto_commit: Whether to auto-commit offsets
            max_poll_records: Max records to poll at once
            session_timeout_ms: Session timeout in milliseconds
        """
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.group_id = group_id
        self.consumer: Optional[KafkaConsumer] = None
        
        self.config = {
            'bootstrap_servers': bootstrap_servers,
            'group_id': group_id,
            'auto_offset_reset': auto_offset_reset,
            'enable_auto_commit': enable_auto_commit,
            'max_poll_records': max_poll_records,
            'session_timeout_ms': session_timeout_ms,
            'value_deserializer': lambda m: json.loads(m.decode('utf-8'))
        }
    
    def connect(self):
        """Establish connection to Kafka."""
        try:
            self.consumer = KafkaConsumer(
                self.topic,
                **self.config
            )
            logger.info(f"Connected to Kafka topic: {self.topic}")
        except KafkaError as e:
            logger.error(f"Failed to connect to Kafka: {e}")
            raise
    
    def disconnect(self):
        """Close Kafka consumer connection."""
        if self.consumer:
            self.consumer.close()
            logger.info("Disconnected from Kafka")
    
    def consume_events(
        self,
        callback: Callable[[Dict[str, Any]], None],
        max_messages: Optional[int] = None
    ):
        """
        Consume events from Kafka and process them with callback.
        
        Args:
            callback: Function to process each event
            max_messages: Maximum number of messages to consume (None for infinite)
        """
        if not self.consumer:
            raise RuntimeError("Consumer not connected. Call connect() first.")
        
        messages_processed = 0
        
        try:
            for message in self.consumer:
                try:
                    event = message.value
                    logger.debug(f"Received event: {event.get('message_guid', 'unknown')}")
                    
                    # Process the event
                    callback(event)
                    
                    # Manually commit offset after successful processing
                    if not self.config['enable_auto_commit']:
                        self.consumer.commit()
                    
                    messages_processed += 1
                    
                    if max_messages and messages_processed >= max_messages:
                        logger.info(f"Reached max messages limit: {max_messages}")
                        break
                    
                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)
                    # Continue processing next message
                    continue
        
        except KeyboardInterrupt:
            logger.info("Consumer interrupted by user")
        except Exception as e:
            logger.error(f"Error in consumer loop: {e}", exc_info=True)
            raise
    
    def consume_batch(self, batch_size: int = 10, timeout_ms: int = 5000) -> list:
        """
        Consume a batch of events.
        
        Args:
            batch_size: Number of messages to consume
            timeout_ms: Timeout for polling
            
        Returns:
            List of events
        """
        if not self.consumer:
            raise RuntimeError("Consumer not connected. Call connect() first.")
        
        events = []
        
        try:
            messages = self.consumer.poll(timeout_ms=timeout_ms, max_records=batch_size)
            
            for topic_partition, records in messages.items():
                for record in records:
                    events.append(record.value)
            
            if events and not self.config['enable_auto_commit']:
                self.consumer.commit()
            
            logger.info(f"Consumed batch of {len(events)} events")
            
        except Exception as e:
            logger.error(f"Error consuming batch: {e}", exc_info=True)
            raise
        
        return events
    
    def get_failed_prechecks(self, event: Dict[str, Any]) -> list:
        """
        Extract failed prechecks from an event.
        
        Args:
            event: Precheck event
            
        Returns:
            List of failed precheck dictionaries
        """
        failed_prechecks = []
        
        precheck_results = event.get('precheck_raw_result', [])
        
        for precheck in precheck_results:
            if precheck.get('result') == 'failure':
                failed_precheck = {
                    'event_guid': event.get('message_guid'),
                    'task_guid': event.get('precheck_task_guid'),
                    'ingredient': event.get('ingredient'),
                    'version': event.get('version'),
                    'precheck_name': precheck.get('precheck_name'),
                    'result': precheck.get('result'),
                    'message': precheck.get('message'),
                    'severity': precheck.get('severity'),
                    'error_codes': precheck.get('error_codes', [])
                }
                failed_prechecks.append(failed_precheck)
        
        return failed_prechecks
