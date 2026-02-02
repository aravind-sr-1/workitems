"""
Migrate organizational decision rules from YAML to MongoDB.

This script reads the org_decision_rules.yaml file and stores it in MongoDB
for dynamic configuration updates without redeployment.
"""

import yaml
import sys
from pathlib import Path
from pymongo import MongoClient
from datetime import datetime
import argparse

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import ConfigLoader


def migrate_rules_to_mongodb(yaml_file: str = None, version: str = None):
    """
    Migrate organizational rules from YAML to MongoDB.
    
    Args:
        yaml_file: Path to YAML file (optional, defaults to config/org_decision_rules.yaml)
        version: Version string for the rules (optional, auto-generated if not provided)
    """
    # Load configuration
    config_loader = ConfigLoader()
    config = config_loader.load()
    
    # Determine YAML file path
    if not yaml_file:
        yaml_file = Path(__file__).parent.parent / config.org_decisions.rules_file
    else:
        yaml_file = Path(yaml_file)
    
    if not yaml_file.exists():
        print(f"ERROR: YAML file not found: {yaml_file}")
        return False
    
    # Load rules from YAML
    print(f"Reading rules from: {yaml_file}")
    with open(yaml_file, 'r') as f:
        rules_data = yaml.safe_load(f)
    
    if not rules_data:
        print("ERROR: No rules data found in YAML file")
        return False
    
    # Generate version if not provided
    if not version:
        version = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    
    # Connect to MongoDB
    print(f"Connecting to MongoDB: {config.mongodb.url}")
    mongo_client = MongoClient(config.mongodb.url)
    db = mongo_client[config.mongodb.database]
    collection = db[config.mongodb.collections['org_rules']]
    
    # Deactivate previous versions
    result = collection.update_many(
        {'active': True},
        {'$set': {'active': False}}
    )
    print(f"Deactivated {result.modified_count} previous rule version(s)")
    
    # Prepare document
    document = {
        **rules_data,
        'version': version,
        'active': True,
        'created_at': datetime.utcnow().isoformat(),
        'updated_at': datetime.utcnow().isoformat(),
        'source': str(yaml_file)
    }
    
    # Insert new rules
    result = collection.insert_one(document)
    print(f"✓ Successfully migrated rules to MongoDB")
    print(f"  Document ID: {result.inserted_id}")
    print(f"  Version: {version}")
    print(f"  Collection: {config.mongodb.collections['org_rules']}")
    
    # Show summary
    print("\nRules Summary:")
    print(f"  Organizations: {len(rules_data.get('organizations', {}))}")
    print(f"  Ingredients: {len(rules_data.get('ingredients', {}))}")
    print(f"  Prechecks: {len(rules_data.get('prechecks', {}))}")
    print(f"  Severities: {len(rules_data.get('severities', {}))}")
    print(f"  Milestones: {len(rules_data.get('milestones', {}))}")
    
    mongo_client.close()
    
    # Clear Redis cache to force reload
    try:
        import redis
        redis_client = redis.from_url(config.redis.url, decode_responses=True)
        redis_client.delete('org_decision_rules')
        print("\n✓ Cleared Redis cache")
    except Exception as e:
        print(f"\nWarning: Could not clear Redis cache: {e}")
    
    return True


def view_current_rules():
    """View the currently active rules in MongoDB."""
    config_loader = ConfigLoader()
    config = config_loader.load()
    
    print(f"Connecting to MongoDB: {config.mongodb.url}")
    mongo_client = MongoClient(config.mongodb.url)
    db = mongo_client[config.mongodb.database]
    collection = db[config.mongodb.collections['org_rules']]
    
    # Get active rules
    rules_doc = collection.find_one(
        {'active': True},
        sort=[('version', -1), ('updated_at', -1)]
    )
    
    if not rules_doc:
        print("No active rules found in MongoDB")
        mongo_client.close()
        return
    
    print("\nActive Rules:")
    print(f"  Version: {rules_doc.get('version')}")
    print(f"  Created: {rules_doc.get('created_at')}")
    print(f"  Updated: {rules_doc.get('updated_at')}")
    print(f"  Source: {rules_doc.get('source')}")
    
    print("\nRules Summary:")
    print(f"  Organizations: {len(rules_doc.get('organizations', {}))}")
    print(f"  Ingredients: {len(rules_doc.get('ingredients', {}))}")
    print(f"  Prechecks: {len(rules_doc.get('prechecks', {}))}")
    print(f"  Severities: {len(rules_doc.get('severities', {}))}")
    print(f"  Milestones: {len(rules_doc.get('milestones', {}))}")
    
    # List all versions
    print("\nAll Versions:")
    all_versions = collection.find().sort('created_at', -1)
    for doc in all_versions:
        status = "ACTIVE" if doc.get('active') else "inactive"
        print(f"  - {doc.get('version')} ({status}) - {doc.get('created_at')}")
    
    mongo_client.close()


def list_versions():
    """List all rule versions in MongoDB."""
    config_loader = ConfigLoader()
    config = config_loader.load()
    
    mongo_client = MongoClient(config.mongodb.url)
    db = mongo_client[config.mongodb.database]
    collection = db[config.mongodb.collections['org_rules']]
    
    versions = collection.find({}, {'version': 1, 'active': 1, 'created_at': 1, 'updated_at': 1}).sort('created_at', -1)
    
    print("\nAll Rule Versions:")
    print("-" * 80)
    for doc in versions:
        status = "✓ ACTIVE" if doc.get('active') else "  inactive"
        print(f"{status}  {doc.get('version'):30s}  Created: {doc.get('created_at')}")
    
    mongo_client.close()


def main():
    parser = argparse.ArgumentParser(description='Manage organizational decision rules in MongoDB')
    parser.add_argument('action', choices=['migrate', 'view', 'list'], 
                       help='Action to perform: migrate (YAML to MongoDB), view (current rules), list (all versions)')
    parser.add_argument('--file', '-f', help='Path to YAML file (for migrate action)')
    parser.add_argument('--version', '-v', help='Version string for rules (for migrate action)')
    
    args = parser.parse_args()
    
    if args.action == 'migrate':
        success = migrate_rules_to_mongodb(args.file, args.version)
        sys.exit(0 if success else 1)
    elif args.action == 'view':
        view_current_rules()
    elif args.action == 'list':
        list_versions()


if __name__ == '__main__':
    main()
