"""Configuration loader for Precheck Processor application."""

import os
import yaml
import json
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class ServiceConfig:
    """Service endpoint configuration."""
    url: str
    timeout: int = 30


@dataclass
class KafkaConfig:
    """Kafka configuration."""
    bootstrap_servers: str
    topic: str
    group_id: str
    auto_offset_reset: str = "earliest"
    enable_auto_commit: bool = False
    max_poll_records: int = 10
    session_timeout_ms: int = 30000


@dataclass
class MongoDBConfig:
    """MongoDB configuration."""
    url: str
    database: str
    collections: Dict[str, str] = field(default_factory=dict)


@dataclass
class RedisConfig:
    """Redis configuration."""
    url: str
    cache_ttl: int = 1800  # 30 minutes in seconds


@dataclass
class ApplicationConfig:
    """Application-specific configuration."""
    batch_size: int = 10
    retry_attempts: int = 3
    retry_delay_seconds: int = 5
    log_level: str = "INFO"


@dataclass
class StatisticsConfig:
    """Statistics tracking configuration."""
    enabled: bool = True
    aggregation_interval_seconds: int = 60


@dataclass
class OrgDecisionsConfig:
    """Organizational decisions configuration."""
    enabled: bool = True
    rules_file: str = "config/org_decision_rules.yaml"


@dataclass
class AppConfig:
    """Main application configuration."""
    services: Dict[str, ServiceConfig]
    kafka: KafkaConfig
    mongodb: MongoDBConfig
    redis: RedisConfig
    application: ApplicationConfig
    statistics: StatisticsConfig
    org_decisions: OrgDecisionsConfig
    org_rules: Optional[Dict[str, Any]] = None


class ConfigLoader:
    """Loads and manages application configuration from environment variables."""
    
    def __init__(self, env_file: str = None):
        """
        Initialize the configuration loader.
        
        Args:
            env_file: Path to .env file (optional, will use system env vars if not provided)
        """
        self.env_file = env_file
        self.base_dir = Path(__file__).parent
        self._config: Optional[AppConfig] = None
        
        # Load .env file if provided
        if env_file and Path(env_file).exists():
            self._load_env_file(env_file)
        elif Path('.env').exists():
            self._load_env_file('.env')
    
    def _load_env_file(self, env_file: str):
        """
        Load environment variables from .env file.
        
        Args:
            env_file: Path to .env file
        """
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    # Don't override existing environment variables
                    if key.strip() not in os.environ:
                        os.environ[key.strip()] = value.strip()
        
    def load(self) -> AppConfig:
        """
        Load configuration from environment variables.
        
        Returns:
            AppConfig: Loaded configuration object
        """
        # Parse services
        services = {
            'ai_neural_engine': ServiceConfig(
                url=os.getenv('AI_ENGINE_URL', 'http://ai-neural-engine-service:8000'),
                timeout=int(os.getenv('AI_ENGINE_TIMEOUT', '30'))
            ),
            'precheck_service': ServiceConfig(
                url=os.getenv('PRECHECK_SERVICE_URL', 'http://precheck-service:8001'),
                timeout=int(os.getenv('PRECHECK_SERVICE_TIMEOUT', '30'))
            ),
            'wiki_service': ServiceConfig(
                url=os.getenv('WIKI_SERVICE_URL', 'http://wiki-qa-service:8002'),
                timeout=int(os.getenv('WIKI_SERVICE_TIMEOUT', '30'))
            ),
            'monitoring_service': ServiceConfig(
                url=os.getenv('MONITORING_SERVICE_URL', 'http://monitoring-service:8003'),
                timeout=int(os.getenv('MONITORING_SERVICE_TIMEOUT', '10'))
            )
        }
        
        # Parse Kafka config
        kafka = KafkaConfig(
            bootstrap_servers=os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'platci-kafdrop.idoc.intel.com:9092'),
            topic=os.getenv('KAFKA_TOPIC', 'platformci_precheck_raw_results'),
            group_id=os.getenv('KAFKA_GROUP_ID', 'precheck_processor_group'),
            auto_offset_reset=os.getenv('KAFKA_AUTO_OFFSET_RESET', 'earliest'),
            enable_auto_commit=os.getenv('KAFKA_ENABLE_AUTO_COMMIT', 'false').lower() == 'true',
            max_poll_records=int(os.getenv('KAFKA_MAX_POLL_RECORDS', '10')),
            session_timeout_ms=int(os.getenv('KAFKA_SESSION_TIMEOUT_MS', '30000'))
        )
        
        # Parse MongoDB config
        mongodb = MongoDBConfig(
            url=os.getenv('MONGODB_URL', 'mongodb://mongodb-service:27017'),
            database=os.getenv('MONGODB_DATABASE', 'precheck_ai_db'),
            collections={
                'processed_events': os.getenv('MONGODB_COLLECTION_EVENTS', 'processed_events'),
                'predictions': os.getenv('MONGODB_COLLECTION_PREDICTIONS', 'predictions'),
                'statistics': os.getenv('MONGODB_COLLECTION_STATISTICS', 'statistics'),
                'training_feedback': os.getenv('MONGODB_COLLECTION_FEEDBACK', 'training_feedback'),
                'org_rules': os.getenv('MONGODB_COLLECTION_ORG_RULES', 'org_decision_rules')
            }
        )
        
        # Parse Redis config
        redis = RedisConfig(
            url=os.getenv('REDIS_URL', 'redis://redis-service:6379/0'),
            cache_ttl=int(os.getenv('REDIS_CACHE_TTL', '1800'))
        )
        
        # Parse application config
        application = ApplicationConfig(
            batch_size=int(os.getenv('APP_BATCH_SIZE', '10')),
            retry_attempts=int(os.getenv('APP_RETRY_ATTEMPTS', '3')),
            retry_delay_seconds=int(os.getenv('APP_RETRY_DELAY_SECONDS', '5')),
            log_level=os.getenv('APP_LOG_LEVEL', 'INFO')
        )
        
        # Parse statistics config
        statistics = StatisticsConfig(
            enabled=os.getenv('STATISTICS_ENABLED', 'true').lower() == 'true',
            aggregation_interval_seconds=int(os.getenv('STATISTICS_AGGREGATION_INTERVAL_SECONDS', '60'))
        )
        
        # Parse org decisions config
        org_decisions = OrgDecisionsConfig(
            enabled=os.getenv('ORG_DECISIONS_ENABLED', 'true').lower() == 'true',
            rules_file=os.getenv('ORG_DECISIONS_RULES_FILE', 'config/org_decision_rules.yaml')
        )
        
        # Load organizational rules if enabled
        org_rules = None
        if org_decisions.enabled:
            org_rules = self._load_org_rules_with_cache(mongodb, redis, org_decisions.rules_file)
        
        self._config = AppConfig(
            services=services,
            kafka=kafka,
            mongodb=mongodb,
            redis=redis,
            application=application,
            statistics=statistics,
            org_decisions=org_decisions,
            org_rules=org_rules
        )
        
        return self._config
    
    def _load_org_rules_with_cache(
        self, 
        mongodb_config: MongoDBConfig, 
        redis_config: RedisConfig,
        fallback_file: str
    ) -> Dict[str, Any]:
        """
        Load organizational decision rules from Redis cache or MongoDB.
        Falls back to YAML file if database is unavailable.
        
        Args:
            mongodb_config: MongoDB configuration
            redis_config: Redis configuration
            fallback_file: Path to fallback YAML file
        
        Returns:
            Dict containing organizational rules
        """
        try:
            import redis
            from pymongo import MongoClient
            
            # Try Redis cache first
            try:
                redis_client = redis.from_url(redis_config.url, decode_responses=True)
                cached_rules = redis_client.get('org_decision_rules')
                
                if cached_rules:
                    logger.info("Loaded org decision rules from Redis cache")
                    return json.loads(cached_rules)
            except Exception as e:
                logger.warning(f"Redis cache unavailable: {e}")
            
            # Try MongoDB
            try:
                mongo_client = MongoClient(mongodb_config.url)
                db = mongo_client[mongodb_config.database]
                collection = db[mongodb_config.collections['org_rules']]
                
                # Get the latest rules document
                rules_doc = collection.find_one(
                    {'active': True},
                    sort=[('version', -1), ('updated_at', -1)]
                )
                
                if rules_doc:
                    # Remove MongoDB _id field
                    rules_data = {k: v for k, v in rules_doc.items() if k not in ['_id', 'active', 'version', 'updated_at', 'created_at']}
                    
                    # Cache in Redis
                    try:
                        redis_client = redis.from_url(redis_config.url, decode_responses=True)
                        redis_client.setex(
                            'org_decision_rules',
                            redis_config.cache_ttl,
                            json.dumps(rules_data)
                        )
                        logger.info("Cached org decision rules in Redis")
                    except Exception as e:
                        logger.warning(f"Failed to cache rules in Redis: {e}")
                    
                    logger.info(f"Loaded org decision rules from MongoDB (version: {rules_doc.get('version', 'unknown')})")
                    mongo_client.close()
                    return rules_data
                
                mongo_client.close()
                logger.warning("No active org decision rules found in MongoDB, falling back to YAML")
                
            except Exception as e:
                logger.warning(f"MongoDB unavailable: {e}, falling back to YAML file")
            
        except ImportError as e:
            logger.warning(f"Redis library not available: {e}, loading from YAML file")
        
        # Fallback to YAML file
        return self._load_org_rules_from_file(fallback_file)
    
    def _load_org_rules_from_file(self, rules_file: str) -> Dict[str, Any]:
        """
        Load organizational decision rules from YAML file (fallback).
        
        Args:
            rules_file: Path to the rules file (relative to base_dir or absolute)
        
        Returns:
            Dict containing organizational rules
        """
        # Try relative to base_dir first
        rules_path = self.base_dir / rules_file
        
        # If not found, try as absolute path
        if not rules_path.exists():
            rules_path = Path(rules_file)
        
        if not rules_path.exists():
            logger.warning(f"Organizational rules file not found: {rules_path}")
            return {}
        
        with open(rules_path, 'r') as f:
            logger.info(f"Loaded org decision rules from YAML file: {rules_path}")
            return yaml.safe_load(f)
    
    def get_config(self) -> AppConfig:
        """
        Get the loaded configuration.
        
        Returns:
            AppConfig: Current configuration
        """
        if self._config is None:
            self.load()
        return self._config
    
    def reload(self) -> AppConfig:
        """
        Reload configuration from environment variables.
        
        Returns:
            AppConfig: Reloaded configuration
        """
        return self.load()
