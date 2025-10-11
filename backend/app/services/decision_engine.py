from typing import Dict, List, Any
from app.utils.logger import get_logger

logger = get_logger(__name__)

class DecisionEngine:
    """
    Makes intelligent decisions about whether to auto-update JOLT specs
    """
    
    def __init__(self, auto_update_threshold: float = 0.9):
        self.auto_update_threshold = auto_update_threshold
        self.suggest_threshold = 0.7
    
    async def decide(
        self,
        confidence: float,
        breaking: bool,
        impact: str,
        changes: List[Dict]
    ) -> Dict[str, Any]:
        """
        Make decision about transformation handling
        
        Returns:
        {
            "action": "auto_update|suggest_with_approval|manual_review",
            "reason": "...",
            "recommendation": "..."
        }
        """
        
        logger.info(f"🤔 Decision inputs - confidence: {confidence:.2f}, breaking: {breaking}, impact: {impact}")
        
        # Rule 1: Breaking changes always require manual review
        if breaking:
            return {
                "action": "manual_review",
                "reason": "Breaking changes detected",
                "recommendation": "Review all breaking changes before applying. Consider API versioning.",
                "priority": "high"
            }
        
        # Rule 2: High impact changes require careful handling
        if impact == "high":
            if confidence > 0.85:
                return {
                    "action": "suggest_with_approval",
                    "reason": "High impact but high confidence",
                    "recommendation": "Review suggested JOLT spec. Approval required before deployment.",
                    "priority": "medium"
                }
            else:
                return {
                    "action": "manual_review",
                    "reason": "High impact with uncertain confidence",
                    "recommendation": "Manual review and testing required due to high impact.",
                    "priority": "high"
                }
        
        # Rule 3: High confidence + low/medium impact = auto-update
        if confidence >= self.auto_update_threshold and impact in ["low", "medium"]:
            return {
                "action": "auto_update",
                "reason": f"High confidence ({confidence:.2f}) with {impact} impact",
                "recommendation": "JOLT spec will be automatically updated. Monitor for 24 hours.",
                "priority": "low"
            }
        
        # Rule 4: Medium confidence = suggest with approval
        if confidence >= self.suggest_threshold:
            return {
                "action": "suggest_with_approval",
                "reason": f"Medium confidence ({confidence:.2f})",
                "recommendation": "Suggested JOLT spec generated. Please review and approve.",
                "priority": "medium"
            }
        
        # Rule 5: Low confidence = manual review
        return {
            "action": "manual_review",
            "reason": f"Low confidence ({confidence:.2f})",
            "recommendation": "Manual review required. Changes are too complex for automatic handling.",
            "priority": "high"
        }
    
    def set_thresholds(self, auto_update: float = None, suggest: float = None):
        """Allow dynamic threshold adjustment"""
        if auto_update is not None:
            self.auto_update_threshold = auto_update
            logger.info(f"Auto-update threshold set to {auto_update}")
        
        if suggest is not None:
            self.suggest_threshold = suggest
            logger.info(f"Suggest threshold set to {suggest}")