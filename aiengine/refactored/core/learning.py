"""
Core Learning Manager
Handles continuous learning and model improvement
"""

import logging
import time
from typing import Any, Dict, List, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class LearningManager:
    """
    Manages learning, pattern extraction, and knowledge accumulation
    """
    
    def __init__(self, neural_engine):
        """
        Initialize learning manager
        
        Args:
            neural_engine: Reference to neural engine
        """
        self.neural_engine = neural_engine
        self.meta_knowledge = defaultdict(lambda: {
            'total_tasks': 0,
            'successful_tasks': 0,
            'patterns': {},
            'performance_metrics': [],
            'learning_count': 0
        })
        self.learning_history = []
        
        logger.info("LearningManager initialized")
    
    def learn_from_task(self, task_id: str, domain: str, input_data: Any, 
                       prediction: Any, ground_truth: Optional[Any] = None,
                       feedback: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Learn from a completed task
        
        Args:
            task_id: Task identifier
            domain: Domain of the task
            input_data: Input data
            prediction: Model prediction
            ground_truth: Ground truth (if available)
            feedback: User feedback (if available)
            
        Returns:
            Dict with learning results
        """
        start_time = time.time()
        
        try:
            # Extract patterns
            patterns = self._extract_patterns(domain, input_data, prediction)
            
            # Update meta-knowledge
            self._update_meta_knowledge(domain, patterns, prediction, feedback)
            
            # Perform learning if ground truth available
            if ground_truth is not None:
                learning_result = self.neural_engine.learn(input_data, ground_truth, feedback)
            else:
                learning_result = {'success': True, 'method': 'pattern_extraction'}
            
            # Record learning event
            self.learning_history.append({
                'task_id': task_id,
                'domain': domain,
                'patterns_discovered': patterns,
                'timestamp': time.time()
            })
            
            execution_time = time.time() - start_time
            
            return {
                'success': True,
                'patterns_discovered': patterns,
                'learning_result': learning_result,
                'execution_time': execution_time
            }
            
        except Exception as e:
            logger.error(f"Learning from task failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'execution_time': time.time() - start_time
            }
    
    def _extract_patterns(self, domain: str, input_data: Any, prediction: Any) -> List[str]:
        """Extract patterns from task"""
        patterns = []
        
        # Convert input to string for pattern matching
        input_str = str(input_data).lower()
        
        # Domain-specific pattern extraction
        if domain == 'precheck_validation':
            if 'test' in input_str:
                patterns.append('testing_analysis')
            if 'security' in input_str:
                patterns.append('security_analysis')
            if 'coverage' in input_str:
                patterns.append('coverage_analysis')
        
        elif domain == 'infrastructure':
            if 'cpu' in input_str:
                patterns.append('cpu_monitoring')
            if 'memory' in input_str:
                patterns.append('memory_monitoring')
            if 'network' in input_str:
                patterns.append('network_monitoring')
        
        elif domain == 'finance':
            if 'price' in input_str:
                patterns.append('price_analysis')
            if 'risk' in input_str:
                patterns.append('risk_analysis')
            if 'portfolio' in input_str:
                patterns.append('portfolio_analysis')
        
        return patterns
    
    def _update_meta_knowledge(self, domain: str, patterns: List[str], 
                               prediction: Any, feedback: Optional[Dict[str, Any]]):
        """Update meta-knowledge base"""
        knowledge = self.meta_knowledge[domain]
        
        # Update task counts
        knowledge['total_tasks'] += 1
        if feedback is None or feedback.get('success', True):
            knowledge['successful_tasks'] += 1
        
        # Update patterns
        for pattern in patterns:
            knowledge['patterns'][pattern] = knowledge['patterns'].get(pattern, 0) + 1
        
        # Update performance metrics
        if feedback and 'confidence' in feedback:
            knowledge['performance_metrics'].append({
                'confidence': feedback['confidence'],
                'timestamp': time.time()
            })
        
        knowledge['learning_count'] += 1
    
    def get_domain_expertise(self, domain: str) -> float:
        """Get expertise level for a domain (0.0 to 1.0)"""
        knowledge = self.meta_knowledge.get(domain)
        if not knowledge:
            return 0.0
        
        # Calculate expertise based on experience
        total_tasks = knowledge['total_tasks']
        success_rate = (knowledge['successful_tasks'] / total_tasks 
                       if total_tasks > 0 else 0.0)
        
        # Expertise grows with experience
        experience_factor = min(total_tasks / 100.0, 1.0)
        expertise = success_rate * experience_factor
        
        return expertise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get learning statistics"""
        total_patterns = sum(
            len(knowledge['patterns']) 
            for knowledge in self.meta_knowledge.values()
        )
        
        return {
            'domains_encountered': len(self.meta_knowledge),
            'total_patterns': total_patterns,
            'total_learning_events': len(self.learning_history),
            'domain_expertise': {
                domain: self.get_domain_expertise(domain)
                for domain in self.meta_knowledge.keys()
            }
        }
