"""Organizational decision rules engine."""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from enum import Enum


class DecisionType(Enum):
    """Types of decisions that can be made."""
    APPROVE = "approve"
    REJECT = "reject"
    MANUAL_REVIEW = "manual_review"
    APPROVE_WITH_COMMENT = "approve_with_comment"


class OrgDecisionEngine:
    """
    Engine for applying organizational decision rules to precheck failures.
    """
    
    def __init__(self, org_rules: Dict[str, Any]):
        """
        Initialize the organizational decision engine.
        
        Args:
            org_rules: Dictionary containing organizational rules
        """
        self.org_rules = org_rules
        self.rules = org_rules.get('rules', {})
        self.milestone_rules = org_rules.get('milestone_rules', {})
        self.project_lifecycle = org_rules.get('project_lifecycle', {})
    
    def get_org_decision(
        self,
        ingredient: str,
        precheck_name: str,
        organization: str,
        severity: str,
        milestone: Optional[str] = None,
        project_start_date: Optional[datetime] = None,
        project_end_date: Optional[datetime] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get organizational decision for a specific precheck failure.
        
        Args:
            ingredient: Ingredient name (e.g., 'GFX')
            precheck_name: Precheck that failed (e.g., 'BATChk')
            organization: Organization name (e.g., 'intel', 'tpv')
            severity: Severity level (e.g., 'S1', 'S2')
            milestone: Current project milestone
            project_start_date: Project start date
            project_end_date: Project end date
            
        Returns:
            Dictionary with org decision details or None if no rule applies
        """
        # Check if there's a specific rule for this precheck and organization
        precheck_rules = self.rules.get(precheck_name, {})
        org_rule = precheck_rules.get(organization.lower(), None)
        
        if not org_rule:
            return None
        
        # Base decision from org rule
        decision = {
            'has_org_decision': True,
            'organization': organization,
            'precheck_name': precheck_name,
            'waiver_allowed': org_rule.get('waiver_allowed', False),
            'escalation_required': org_rule.get('escalation_required', False),
            'approver': org_rule.get('approver', 'Unknown'),
            'notes': org_rule.get('notes', ''),
            'auto_decision': org_rule.get('auto_decision', 'manual_review'),
            'escalation_to': org_rule.get('escalation_to', []),
            'waiver_duration_days': org_rule.get('waiver_duration_days', None),
            'milestone_restriction': org_rule.get('milestone_restriction', None)
        }
        
        # Apply severity overrides if present
        severity_override = org_rule.get('severity_override', {})
        if severity in severity_override:
            decision['auto_decision'] = severity_override[severity]
            decision['severity_override_applied'] = True
        
        # Apply milestone-specific rules
        if milestone:
            milestone_decision = self._apply_milestone_rules(
                milestone, severity, org_rule
            )
            decision.update(milestone_decision)
        
        # Apply project lifecycle rules
        if project_start_date or project_end_date:
            lifecycle_decision = self._apply_lifecycle_rules(
                project_start_date, project_end_date, org_rule
            )
            decision.update(lifecycle_decision)
        
        return decision
    
    def _apply_milestone_rules(
        self,
        milestone: str,
        severity: str,
        org_rule: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply milestone-specific rules.
        
        Args:
            milestone: Current milestone
            severity: Severity level
            org_rule: Organization-specific rule
            
        Returns:
            Dictionary with milestone-specific decision adjustments
        """
        result = {}
        
        milestone_rule = self.milestone_rules.get(milestone.lower(), {})
        
        if not milestone_rule:
            return result
        
        # Check milestone restriction
        milestone_restriction = org_rule.get('milestone_restriction')
        if milestone_restriction:
            if milestone.lower() != milestone_restriction.lower():
                result['milestone_restriction_violated'] = True
                result['milestone_message'] = (
                    f"Waiver only allowed for {milestone_restriction}, "
                    f"current milestone: {milestone}"
                )
        
        # Check severity threshold
        threshold = milestone_rule.get('default_severity_threshold')
        if threshold:
            result['severity_threshold'] = threshold
            result['severity_check'] = self._compare_severity(severity, threshold)
        
        # Check if waivers are allowed for this milestone
        if not milestone_rule.get('allow_waivers', True):
            result['waiver_blocked_by_milestone'] = True
            result['waiver_blocked_message'] = (
                f"Waivers not allowed for milestone: {milestone}"
            )
        
        # Check if escalation is required for this milestone
        if milestone_rule.get('escalation_required', False):
            result['milestone_escalation_required'] = True
        
        # Check if failures should block for this milestone
        if milestone_rule.get('block_on_failure', False):
            result['block_on_failure'] = True
        
        return result
    
    def _apply_lifecycle_rules(
        self,
        project_start_date: Optional[datetime],
        project_end_date: Optional[datetime],
        org_rule: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply project lifecycle rules.
        
        Args:
            project_start_date: Project start date
            project_end_date: Project end date
            org_rule: Organization-specific rule
            
        Returns:
            Dictionary with lifecycle-specific decision adjustments
        """
        result = {}
        now = datetime.now()
        
        # Check if in start grace period
        if project_start_date:
            grace_period = self.project_lifecycle.get('start_grace_period_days', 30)
            grace_end = project_start_date + timedelta(days=grace_period)
            
            if now <= grace_end:
                result['in_start_grace_period'] = True
                result['grace_period_message'] = (
                    f"In start grace period (ends {grace_end.strftime('%Y-%m-%d')})"
                )
                result['grace_period_leniency'] = True
        
        # Check if approaching project end
        if project_end_date:
            grace_period = self.project_lifecycle.get('end_grace_period_days', 0)
            critical_start = project_end_date - timedelta(days=grace_period)
            
            if now >= critical_start:
                result['approaching_deadline'] = True
                result['deadline_message'] = (
                    f"Approaching project deadline ({project_end_date.strftime('%Y-%m-%d')})"
                )
                result['stricter_enforcement'] = True
        
        # Check if in mid-project
        if project_start_date and project_end_date:
            mid_threshold = self.project_lifecycle.get('mid_project_threshold_days', 180)
            days_from_start = (now - project_start_date).days
            days_to_end = (project_end_date - now).days
            
            if days_from_start > mid_threshold and days_to_end > mid_threshold:
                result['in_mid_project'] = True
                result['project_phase'] = 'mid'
            elif days_from_start <= mid_threshold:
                result['project_phase'] = 'start'
            else:
                result['project_phase'] = 'end'
        
        return result
    
    def _compare_severity(self, severity1: str, severity2: str) -> int:
        """
        Compare two severity levels.
        
        Args:
            severity1: First severity level
            severity2: Second severity level
            
        Returns:
            -1 if severity1 < severity2, 0 if equal, 1 if severity1 > severity2
        """
        severity_order = {'S1': 1, 'S2': 2, 'S3': 3, 'S4': 4}
        
        s1_val = severity_order.get(severity1, 999)
        s2_val = severity_order.get(severity2, 999)
        
        if s1_val < s2_val:
            return -1
        elif s1_val > s2_val:
            return 1
        else:
            return 0
    
    def should_apply_org_decision(
        self,
        ai_decision: str,
        org_decision: Dict[str, Any]
    ) -> bool:
        """
        Determine if org decision should override AI decision.
        
        Args:
            ai_decision: Decision from AI engine
            org_decision: Organizational decision
            
        Returns:
            True if org decision should be applied
        """
        # Always apply org decision if it's more restrictive
        auto_decision = org_decision.get('auto_decision', 'manual_review')
        
        # Org decision takes precedence in these cases:
        if auto_decision == 'reject':
            return True
        
        if org_decision.get('block_on_failure', False):
            return True
        
        if org_decision.get('waiver_blocked_by_milestone', False):
            return True
        
        if org_decision.get('stricter_enforcement', False):
            return True
        
        # In grace period, AI decision can be more lenient
        if org_decision.get('in_start_grace_period', False):
            return False
        
        return False
