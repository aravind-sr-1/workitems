"""
Dynamic Org Rules Manager - Update rules without redeployment.

This module provides utilities to update organizational decision rules
in MongoDB, which are cached in Redis with automatic expiration.
"""

import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from pymongo import MongoClient
import redis

logger = logging.getLogger(__name__)


class OrgRulesManager:
    """Manager for dynamically updating organizational decision rules."""
    
    def __init__(self, mongodb_url: str, mongodb_database: str, redis_url: str, 
                 org_rules_collection: str = 'org_decision_rules', cache_ttl: int = 1800):
        """
        Initialize the org rules manager.
        
        Args:
            mongodb_url: MongoDB connection URL
            mongodb_database: MongoDB database name
            redis_url: Redis connection URL
            org_rules_collection: MongoDB collection name for org rules
            cache_ttl: Redis cache TTL in seconds (default: 1800 = 30 minutes)
        """
        self.mongodb_url = mongodb_url
        self.mongodb_database = mongodb_database
        self.redis_url = redis_url
        self.org_rules_collection = org_rules_collection
        self.cache_ttl = cache_ttl
    
    def update_rules(self, rules_data: Dict[str, Any], version: Optional[str] = None) -> str:
        """
        Update organizational rules in MongoDB and clear Redis cache.
        
        Args:
            rules_data: Dictionary containing the rules
            version: Optional version string (auto-generated if not provided)
            
        Returns:
            Version string of the updated rules
        """
        # Generate version if not provided
        if not version:
            version = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Connect to MongoDB
        mongo_client = MongoClient(self.mongodb_url)
        db = mongo_client[self.mongodb_database]
        collection = db[self.org_rules_collection]
        
        # Deactivate previous versions
        collection.update_many(
            {'active': True},
            {'$set': {'active': False}}
        )
        
        # Prepare document
        document = {
            **rules_data,
            'version': version,
            'active': True,
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat()
        }
        
        # Insert new rules
        result = collection.insert_one(document)
        mongo_client.close()
        
        # Clear Redis cache to force reload
        self._clear_cache()
        
        logger.info(f"Updated org rules to version {version}, document ID: {result.inserted_id}")
        return version
    
    def get_active_rules(self) -> Optional[Dict[str, Any]]:
        """
        Get currently active rules from MongoDB.
        
        Returns:
            Dictionary containing active rules or None
        """
        mongo_client = MongoClient(self.mongodb_url)
        db = mongo_client[self.mongodb_database]
        collection = db[self.org_rules_collection]
        
        rules_doc = collection.find_one(
            {'active': True},
            sort=[('version', -1), ('updated_at', -1)]
        )
        
        mongo_client.close()
        
        if rules_doc:
            # Remove MongoDB metadata fields
            return {k: v for k, v in rules_doc.items() 
                   if k not in ['_id', 'active', 'version', 'updated_at', 'created_at', 'source']}
        return None
    
    def update_organization_rules(self, org_name: str, org_rules: Dict[str, Any]) -> str:
        """
        Update rules for a specific organization.
        
        Args:
            org_name: Organization name
            org_rules: Rules dictionary for the organization
            
        Returns:
            New version string
        """
        # Get current rules
        current_rules = self.get_active_rules() or {}
        
        # Update organization section
        if 'organizations' not in current_rules:
            current_rules['organizations'] = {}
        
        current_rules['organizations'][org_name] = org_rules
        
        # Save updated rules
        version = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_org_{org_name}"
        return self.update_rules(current_rules, version)
    
    def update_ingredient_rules(self, ingredient_name: str, ingredient_rules: Dict[str, Any]) -> str:
        """
        Update rules for a specific ingredient.
        
        Args:
            ingredient_name: Ingredient name
            ingredient_rules: Rules dictionary for the ingredient
            
        Returns:
            New version string
        """
        current_rules = self.get_active_rules() or {}
        
        if 'ingredients' not in current_rules:
            current_rules['ingredients'] = {}
        
        current_rules['ingredients'][ingredient_name] = ingredient_rules
        
        version = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_ing_{ingredient_name}"
        return self.update_rules(current_rules, version)
    
    def update_precheck_rules(self, precheck_name: str, precheck_rules: Dict[str, Any]) -> str:
        """
        Update rules for a specific precheck.
        
        Args:
            precheck_name: Precheck name
            precheck_rules: Rules dictionary for the precheck
            
        Returns:
            New version string
        """
        current_rules = self.get_active_rules() or {}
        
        if 'prechecks' not in current_rules:
            current_rules['prechecks'] = {}
        
        current_rules['prechecks'][precheck_name] = precheck_rules
        
        version = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_check_{precheck_name}"
        return self.update_rules(current_rules, version)
    
    def _clear_cache(self):
        """Clear org rules from Redis cache."""
        try:
            redis_client = redis.from_url(self.redis_url, decode_responses=True)
            redis_client.delete('org_decision_rules')
            logger.info("Cleared org rules from Redis cache")
        except Exception as e:
            logger.warning(f"Failed to clear Redis cache: {e}")
    
    def force_cache_refresh(self):
        """
        Force refresh the Redis cache with current MongoDB rules.
        """
        rules = self.get_active_rules()
        if rules:
            try:
                redis_client = redis.from_url(self.redis_url, decode_responses=True)
                redis_client.setex(
                    'org_decision_rules',
                    self.cache_ttl,
                    json.dumps(rules)
                )
                logger.info("Refreshed org rules in Redis cache")
            except Exception as e:
                logger.error(f"Failed to refresh cache: {e}")
    
    def list_versions(self, limit: int = 10) -> list:
        """
        List recent rule versions.
        
        Args:
            limit: Maximum number of versions to return
            
        Returns:
            List of version documents
        """
        mongo_client = MongoClient(self.mongodb_url)
        db = mongo_client[self.mongodb_database]
        collection = db[self.org_rules_collection]
        
        versions = list(collection.find(
            {},
            {'version': 1, 'active': 1, 'created_at': 1, 'updated_at': 1, '_id': 0}
        ).sort('created_at', -1).limit(limit))
        
        mongo_client.close()
        return versions
