"""FastAPI web application for human feedback and querying results."""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# Request/Response Models
class HumanFeedbackRequest(BaseModel):
    """Request model for submitting human feedback."""
    prediction_id: str = Field(..., description="ID of the prediction to provide feedback for")
    human_decision: str = Field(..., description="Human decision (AUTO_APPROVE, AUTO_REJECT, REQUIRE_MANUAL_REVIEW)")
    user: Optional[str] = Field(None, description="User who made the decision")
    notes: Optional[str] = Field(None, description="Additional notes or comments")


class HumanFeedbackResponse(BaseModel):
    """Response model for feedback submission."""
    success: bool
    message: str
    feedback_id: Optional[str] = None


class PredictionResponse(BaseModel):
    """Response model for prediction data."""
    prediction_id: str
    event_guid: str
    precheck_name: str
    ingredient: str
    error_code: str
    severity: str
    decision: str
    confidence: float
    explanation: str
    risk_level: str
    risk_score: float
    created_at: str
    org_decision: Optional[Dict[str, Any]] = None
    human_feedback: Optional[Dict[str, Any]] = None


class ProcessedEventResponse(BaseModel):
    """Response model for processed event data."""
    event_guid: str
    task_guid: str
    ingredient: str
    version: str
    precheck_name: str
    result: str
    severity: str
    message: str
    processed_at: str
    prediction_id: Optional[str] = None
    ai_decision: Optional[str] = None
    final_decision: Optional[str] = None
    confidence: Optional[float] = None


class StatisticsResponse(BaseModel):
    """Response model for statistics."""
    total_events_processed: int
    total_failures_analyzed: int
    predictions_requested: int
    predictions_succeeded: int
    predictions_failed: int
    predictions_accepted: int
    predictions_rejected: int
    predictions_modified: int
    training_feedbacks_submitted: int
    org_decisions_applied: int
    manual_reviews_required: int
    avg_confidence: float
    success_rate: float
    by_ingredient: Dict[str, int]
    by_precheck: Dict[str, int]
    by_severity: Dict[str, int]
    by_decision: Dict[str, int]


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    version: str
    timestamp: str


def create_api_app(processor_instance) -> FastAPI:
    """
    Create and configure FastAPI application.
    
    Args:
        processor_instance: Instance of PrecheckProcessor
        
    Returns:
        Configured FastAPI application
    """
    app = FastAPI(
        title="Precheck Processor API",
        description="API for submitting human feedback and querying AI prediction results",
        version="1.0.0"
    )
    
    @app.get("/", response_model=HealthResponse)
    async def root():
        """Root endpoint with basic info."""
        return {
            "status": "running",
            "version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @app.get("/health", response_model=HealthResponse)
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @app.post("/api/feedback", response_model=HumanFeedbackResponse)
    async def submit_feedback(feedback: HumanFeedbackRequest):
        """
        Submit human feedback for a prediction.
        
        This endpoint allows humans to provide feedback on AI predictions,
        which will be used to train and improve the AI model.
        """
        try:
            logger.info(f"Received feedback for prediction {feedback.prediction_id}")
            
            # Submit feedback through processor
            processor_instance.submit_human_feedback(
                prediction_id=feedback.prediction_id,
                human_decision=feedback.human_decision,
                user=feedback.user,
                notes=feedback.notes
            )
            
            return {
                "success": True,
                "message": "Feedback submitted successfully",
                "feedback_id": feedback.prediction_id
            }
            
        except Exception as e:
            logger.error(f"Error submitting feedback: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/predictions", response_model=List[PredictionResponse])
    async def get_predictions(
        limit: int = Query(50, ge=1, le=500, description="Maximum number of predictions to return"),
        ingredient: Optional[str] = Query(None, description="Filter by ingredient"),
        precheck_name: Optional[str] = Query(None, description="Filter by precheck name"),
        decision: Optional[str] = Query(None, description="Filter by decision"),
        needs_review: Optional[bool] = Query(None, description="Filter predictions requiring manual review"),
        no_feedback: Optional[bool] = Query(None, description="Filter predictions without human feedback")
    ):
        """
        Get list of predictions with optional filters.
        
        Use this endpoint to find predictions that need human review.
        """
        try:
            db = processor_instance.db_handler
            collection = db.collections.get('predictions')
            
            if collection is None:
                raise HTTPException(status_code=500, detail="Predictions collection not found")
            
            # Build query filter
            query_filter = {}
            
            if ingredient:
                query_filter['ingredient'] = ingredient
            
            if precheck_name:
                query_filter['precheck_name'] = precheck_name
            
            if decision:
                query_filter['decision'] = decision
            
            if needs_review is True:
                query_filter['decision'] = 'REQUIRE_MANUAL_REVIEW'
            
            if no_feedback is True:
                query_filter['feedback_submitted'] = False
            
            # Query database
            cursor = collection.find(query_filter).sort('created_at', -1).limit(limit)
            predictions = list(cursor)
            
            # Convert to response model
            result = []
            for pred in predictions:
                result.append(PredictionResponse(
                    prediction_id=pred['prediction_id'],
                    event_guid=pred['event_guid'],
                    precheck_name=pred['precheck_name'],
                    ingredient=pred['ingredient'],
                    error_code=pred['error_code'],
                    severity=pred['severity'],
                    decision=pred['decision'],
                    confidence=pred['confidence'],
                    explanation=pred['explanation'],
                    risk_level=pred['risk_level'],
                    risk_score=pred['risk_score'],
                    created_at=pred['created_at'],
                    org_decision=pred.get('org_decision'),
                    human_feedback=pred.get('human_feedback')
                ))
            
            return result
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching predictions: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/predictions/{prediction_id}", response_model=PredictionResponse)
    async def get_prediction_by_id(prediction_id: str):
        """
        Get a specific prediction by ID.
        
        Use this endpoint to get details about a specific prediction.
        """
        try:
            db = processor_instance.db_handler
            prediction = db.get_prediction_by_id(prediction_id)
            
            if not prediction:
                raise HTTPException(status_code=404, detail=f"Prediction {prediction_id} not found")
            
            return PredictionResponse(
                prediction_id=prediction['prediction_id'],
                event_guid=prediction['event_guid'],
                precheck_name=prediction['precheck_name'],
                ingredient=prediction['ingredient'],
                error_code=prediction['error_code'],
                severity=prediction['severity'],
                decision=prediction['decision'],
                confidence=prediction['confidence'],
                explanation=prediction['explanation'],
                risk_level=prediction['risk_level'],
                risk_score=prediction['risk_score'],
                created_at=prediction['created_at'],
                org_decision=prediction.get('org_decision'),
                human_feedback=prediction.get('human_feedback')
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching prediction: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/events", response_model=List[ProcessedEventResponse])
    async def get_events(
        limit: int = Query(50, ge=1, le=500, description="Maximum number of events to return"),
        ingredient: Optional[str] = Query(None, description="Filter by ingredient"),
        precheck_name: Optional[str] = Query(None, description="Filter by precheck name")
    ):
        """
        Get list of processed events.
        
        Use this endpoint to see all processed precheck events.
        """
        try:
            db = processor_instance.db_handler
            collection = db.collections.get('processed_events')
            
            if collection is None:
                raise HTTPException(status_code=500, detail="Processed events collection not found")
            
            # Build query filter
            query_filter = {}
            
            if ingredient:
                query_filter['ingredient'] = ingredient
            
            if precheck_name:
                query_filter['precheck_name'] = precheck_name
            
            # Query database
            cursor = collection.find(query_filter).sort('processed_at', -1).limit(limit)
            events = list(cursor)
            
            # Convert to response model
            result = []
            for event in events:
                result.append(ProcessedEventResponse(
                    event_guid=event['event_guid'],
                    task_guid=event['task_guid'],
                    ingredient=event['ingredient'],
                    version=event['version'],
                    precheck_name=event['precheck_name'],
                    result=event['result'],
                    severity=event['severity'],
                    message=event['message'],
                    processed_at=event['processed_at'],
                    prediction_id=event.get('prediction_id'),
                    ai_decision=event.get('ai_decision'),
                    final_decision=event.get('final_decision'),
                    confidence=event.get('confidence')
                ))
            
            return result
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching events: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/events/{event_guid}", response_model=Dict[str, Any])
    async def get_event_with_predictions(event_guid: str):
        """
        Get a specific event with all its predictions.
        
        Use this endpoint to get complete details about an event and all predictions made for it.
        """
        try:
            db = processor_instance.db_handler
            
            # Get event
            events_collection = db.collections.get('processed_events')
            event = events_collection.find_one({'event_guid': event_guid})
            
            if not event:
                raise HTTPException(status_code=404, detail=f"Event {event_guid} not found")
            
            # Get all predictions for this event
            predictions_collection = db.collections.get('predictions')
            predictions_cursor = predictions_collection.find({'event_guid': event_guid})
            
            # Convert predictions to serializable format (remove MongoDB _id)
            predictions = []
            for pred in predictions_cursor:
                # Remove _id field which contains ObjectId (not serializable)
                pred_dict = {k: v for k, v in pred.items() if k != '_id'}
                predictions.append(pred_dict)
            
            return {
                "event": {
                    "event_guid": event['event_guid'],
                    "task_guid": event['task_guid'],
                    "ingredient": event['ingredient'],
                    "version": event['version'],
                    "precheck_name": event['precheck_name'],
                    "result": event['result'],
                    "severity": event['severity'],
                    "message": event['message'],
                    "processed_at": event['processed_at'],
                    "ai_decision": event.get('ai_decision'),
                    "final_decision": event.get('final_decision'),
                    "confidence": event.get('confidence')
                },
                "predictions": predictions,
                "prediction_count": len(predictions)
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching event: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/statistics", response_model=StatisticsResponse)
    async def get_statistics():
        """
        Get current statistics.
        
        Use this endpoint to get real-time statistics about predictions and processing.
        """
        try:
            if not processor_instance.stats_tracker:
                raise HTTPException(status_code=503, detail="Statistics tracking is disabled")
            
            stats = processor_instance.stats_tracker.get_current_statistics()
            
            return StatisticsResponse(**stats)
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching statistics: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/statistics/history", response_model=List[StatisticsResponse])
    async def get_statistics_history(
        limit: int = Query(10, ge=1, le=100, description="Number of historical records to return")
    ):
        """
        Get historical statistics.
        
        Use this endpoint to see statistics trends over time.
        """
        try:
            db = processor_instance.db_handler
            stats_list = db.get_recent_statistics(limit=limit)
            
            result = []
            for stats in stats_list:
                result.append(StatisticsResponse(**stats))
            
            return result
            
        except Exception as e:
            logger.error(f"Error fetching statistics history: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    return app
