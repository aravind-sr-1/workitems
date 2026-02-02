"""MongoDB database handler."""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError


logger = logging.getLogger(__name__)


class MongoDBHandler:
    """Handler for MongoDB operations."""
    
    def __init__(self, connection_url: str, database_name: str, collections: Dict[str, str]):
        """
        Initialize MongoDB handler.
        
        Args:
            connection_url: MongoDB connection URL
            database_name: Database name
            collections: Dictionary of collection names
        """
        self.connection_url = connection_url
        self.database_name = database_name
        self.collection_names = collections
        self.client: Optional[MongoClient] = None
        self.db = None
        self.collections = {}
    
    def connect(self):
        """Establish connection to MongoDB."""
        try:
            self.client = MongoClient(self.connection_url)
            self.db = self.client[self.database_name]
            
            # Initialize collections
            for key, collection_name in self.collection_names.items():
                self.collections[key] = self.db[collection_name]
            
            # Create indexes
            self._create_indexes()
            
            logger.info(f"Connected to MongoDB database: {self.database_name}")
        
        except PyMongoError as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def disconnect(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
    
    def _create_indexes(self):
        """Create indexes for collections."""
        try:
            # Processed events indexes
            processed_events = self.collections.get('processed_events')
            if processed_events is not None:
                processed_events.create_index([('event_guid', ASCENDING)], unique=True)
                processed_events.create_index([('processed_at', DESCENDING)])
                processed_events.create_index([('ingredient', ASCENDING)])
                processed_events.create_index([('precheck_name', ASCENDING)])
            
            # Predictions indexes
            predictions = self.collections.get('predictions')
            if predictions is not None:
                predictions.create_index([('prediction_id', ASCENDING)], unique=True)
                predictions.create_index([('event_guid', ASCENDING)])
                predictions.create_index([('created_at', DESCENDING)])
                predictions.create_index([('feedback_submitted', ASCENDING)])
            
            # Statistics indexes
            statistics = self.collections.get('statistics')
            if statistics is not None:
                statistics.create_index([('period_start', DESCENDING)])
                statistics.create_index([('period_end', DESCENDING)])
            
            # Training feedback indexes
            training_feedback = self.collections.get('training_feedback')
            if training_feedback is not None:
                training_feedback.create_index([('feedback_id', ASCENDING)], unique=True)
                training_feedback.create_index([('prediction_id', ASCENDING)])
                training_feedback.create_index([('created_at', DESCENDING)])
                training_feedback.create_index([('submitted_to_ai', ASCENDING)])
            
            logger.info("Database indexes created successfully")
        
        except PyMongoError as e:
            logger.error(f"Failed to create indexes: {e}")
    
    def save_processed_event(self, event_data: Dict[str, Any]) -> bool:
        """
        Save a processed event to the database.
        
        Args:
            event_data: Event data to save
            
        Returns:
            True if saved successfully
        """
        try:
            collection = self.collections.get('processed_events')
            if collection is None:
                raise ValueError("Processed events collection not found")
            
            collection.update_one(
                {'event_guid': event_data['event_guid']},
                {'$set': event_data},
                upsert=True
            )
            
            logger.debug(f"Saved processed event: {event_data['event_guid']}")
            return True
        
        except PyMongoError as e:
            logger.error(f"Failed to save processed event: {e}")
            return False
    
    def save_prediction(self, prediction_data: Dict[str, Any]) -> bool:
        """
        Save a prediction to the database.
        
        Args:
            prediction_data: Prediction data to save
            
        Returns:
            True if saved successfully
        """
        try:
            collection = self.collections.get('predictions')
            if collection is None:
                raise ValueError("Predictions collection not found")
            
            collection.update_one(
                {'prediction_id': prediction_data['prediction_id']},
                {'$set': prediction_data},
                upsert=True
            )
            
            logger.debug(f"Saved prediction: {prediction_data['prediction_id']}")
            return True
        
        except PyMongoError as e:
            logger.error(f"Failed to save prediction: {e}")
            return False
    
    def save_statistics(self, stats_data: Dict[str, Any]) -> bool:
        """
        Save statistics to the database.
        
        Args:
            stats_data: Statistics data to save
            
        Returns:
            True if saved successfully
        """
        try:
            collection = self.collections.get('statistics')
            if collection is None:
                raise ValueError("Statistics collection not found")
            
            collection.insert_one(stats_data)
            
            logger.debug("Saved statistics")
            return True
        
        except PyMongoError as e:
            logger.error(f"Failed to save statistics: {e}")
            return False
    
    def save_training_feedback(self, feedback_data: Dict[str, Any]) -> bool:
        """
        Save training feedback to the database.
        
        Args:
            feedback_data: Feedback data to save
            
        Returns:
            True if saved successfully
        """
        try:
            collection = self.collections.get('training_feedback')
            if collection is None:
                raise ValueError("Training feedback collection not found")
            
            collection.update_one(
                {'feedback_id': feedback_data['feedback_id']},
                {'$set': feedback_data},
                upsert=True
            )
            
            logger.debug(f"Saved training feedback: {feedback_data['feedback_id']}")
            return True
        
        except PyMongoError as e:
            logger.error(f"Failed to save training feedback: {e}")
            return False
    
    def get_prediction_by_id(self, prediction_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a prediction by ID.
        
        Args:
            prediction_id: Prediction ID
            
        Returns:
            Prediction data or None
        """
        try:
            collection = self.collections.get('predictions')
            if collection is None:
                return None
            
            return collection.find_one({'prediction_id': prediction_id})
        
        except PyMongoError as e:
            logger.error(f"Failed to get prediction: {e}")
            return None
    
    def get_recent_statistics(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent statistics records.
        
        Args:
            limit: Maximum number of records to return
            
        Returns:
            List of statistics records
        """
        try:
            collection = self.collections.get('statistics')
            if collection is None:
                return []
            
            cursor = collection.find().sort('period_end', DESCENDING).limit(limit)
            return list(cursor)
        
        except PyMongoError as e:
            logger.error(f"Failed to get statistics: {e}")
            return []
    
    def get_pending_feedbacks(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get training feedbacks that haven't been submitted to AI yet.
        
        Args:
            limit: Maximum number of records to return
            
        Returns:
            List of feedback records
        """
        try:
            collection = self.collections.get('training_feedback')
            if collection is None:
                return []
            
            cursor = collection.find({'submitted_to_ai': False}).limit(limit)
            return list(cursor)
        
        except PyMongoError as e:
            logger.error(f"Failed to get pending feedbacks: {e}")
            return []
    
    def mark_feedback_submitted(self, feedback_id: str) -> bool:
        """
        Mark a feedback as submitted to AI.
        
        Args:
            feedback_id: Feedback ID
            
        Returns:
            True if updated successfully
        """
        try:
            collection = self.collections.get('training_feedback')
            if collection is None:
                return False
            
            result = collection.update_one(
                {'feedback_id': feedback_id},
                {'$set': {'submitted_to_ai': True}}
            )
            
            return result.modified_count > 0
        
        except PyMongoError as e:
            logger.error(f"Failed to mark feedback as submitted: {e}")
            return False
    
    def update_prediction_with_feedback(
        self,
        prediction_id: str,
        human_feedback: Dict[str, Any]
    ) -> bool:
        """
        Update a prediction with human feedback.
        
        Args:
            prediction_id: Prediction ID
            human_feedback: Human feedback data
            
        Returns:
            True if updated successfully
        """
        try:
            collection = self.collections.get('predictions')
            if collection is None:
                return False
            
            result = collection.update_one(
                {'prediction_id': prediction_id},
                {
                    '$set': {
                        'human_feedback': human_feedback,
                        'feedback_submitted': True
                    }
                }
            )
            
            return result.modified_count > 0
        
        except PyMongoError as e:
            logger.error(f"Failed to update prediction with feedback: {e}")
            return False
