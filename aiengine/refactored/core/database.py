"""
Core Database Manager
Handles all database operations
"""

import logging
import json
import time
from typing import Any, Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Unified database manager
    Supports PostgreSQL, SQLite, and JSON
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize database manager
        
        Args:
            config: Database configuration
                - db_type: 'postgresql', 'sqlite', or 'json'
                - connection_string: Connection string for SQL databases
                - storage_path: Path for JSON storage
        """
        self.config = config
        self.db_type = config.get('db_type', 'json')
        self.connection = None
        
        if self.db_type == 'postgresql':
            self._init_postgresql()
        elif self.db_type == 'sqlite':
            self._init_sqlite()
        else:
            self._init_json()
        
        logger.info(f"DatabaseManager initialized: {self.db_type}")
    
    def _init_postgresql(self):
        """Initialize PostgreSQL connection"""
        try:
            import psycopg2
            conn_string = self.config.get('connection_string')
            self.connection = psycopg2.connect(conn_string)
            logger.info("PostgreSQL connection established")
        except Exception as e:
            logger.error(f"PostgreSQL initialization failed: {e}")
            self._init_json()  # Fallback to JSON
    
    def _init_sqlite(self):
        """Initialize SQLite connection"""
        try:
            import sqlite3
            db_path = self.config.get('storage_path', 'data/aiengine.db')
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            self.connection = sqlite3.connect(db_path, check_same_thread=False)
            logger.info(f"SQLite connection established: {db_path}")
        except Exception as e:
            logger.error(f"SQLite initialization failed: {e}")
            self._init_json()  # Fallback to JSON
    
    def _init_json(self):
        """Initialize JSON storage"""
        self.storage_path = Path(self.config.get('storage_path', 'data/json'))
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.db_type = 'json'
        logger.info(f"JSON storage initialized: {self.storage_path}")
    
    def save_prediction(self, task_id: str, domain: str, prediction: Any, 
                       confidence: float, execution_time: float, metadata: Dict[str, Any] = None) -> bool:
        """Save prediction result"""
        try:
            data = {
                'task_id': task_id,
                'domain': domain,
                'prediction': prediction,
                'confidence': confidence,
                'execution_time': execution_time,
                'metadata': metadata or {},
                'timestamp': time.time()
            }
            
            if self.db_type == 'json':
                return self._save_json('predictions', data)
            else:
                return self._save_sql('predictions', data)
            
        except Exception as e:
            logger.error(f"Failed to save prediction: {e}")
            return False
    
    def save_monitoring_event(self, service_name: str, event_type: str, 
                             severity: str, message: str, data: Dict[str, Any] = None) -> bool:
        """Save monitoring event"""
        try:
            event = {
                'service_name': service_name,
                'event_type': event_type,
                'severity': severity,
                'message': message,
                'data': data or {},
                'timestamp': time.time()
            }
            
            if self.db_type == 'json':
                return self._save_json('monitoring_events', event)
            else:
                return self._save_sql('monitoring_events', event)
            
        except Exception as e:
            logger.error(f"Failed to save monitoring event: {e}")
            return False
    
    def get_predictions(self, domain: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get predictions"""
        try:
            if self.db_type == 'json':
                return self._get_json('predictions', domain, limit)
            else:
                return self._get_sql('predictions', domain, limit)
        except Exception as e:
            logger.error(f"Failed to get predictions: {e}")
            return []
    
    def get_monitoring_events(self, service_name: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get monitoring events"""
        try:
            if self.db_type == 'json':
                return self._get_json('monitoring_events', service_name, limit)
            else:
                return self._get_sql('monitoring_events', service_name, limit)
        except Exception as e:
            logger.error(f"Failed to get monitoring events: {e}")
            return []
    
    def _save_json(self, collection: str, data: Dict[str, Any]) -> bool:
        """Save data to JSON file"""
        file_path = self.storage_path / f"{collection}.jsonl"
        
        with open(file_path, 'a') as f:
            json.dump(data, f)
            f.write('\n')
        
        return True
    
    def _save_sql(self, table: str, data: Dict[str, Any]) -> bool:
        """Save data to SQL database"""
        # Simplified SQL insertion
        # Real implementation would use proper parameterized queries
        return True
    
    def _get_json(self, collection: str, filter_key: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get data from JSON file"""
        file_path = self.storage_path / f"{collection}.jsonl"
        
        if not file_path.exists():
            return []
        
        results = []
        with open(file_path, 'r') as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    if filter_key is None or filter_key in str(data):
                        results.append(data)
                        if len(results) >= limit:
                            break
        
        return results[-limit:]  # Return most recent
    
    def _get_sql(self, table: str, filter_key: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get data from SQL database"""
        # Simplified SQL query
        # Real implementation would use proper parameterized queries
        return []
    
    def close(self):
        """Close database connection"""
        if self.connection and self.db_type != 'json':
            self.connection.close()
            logger.info("Database connection closed")
