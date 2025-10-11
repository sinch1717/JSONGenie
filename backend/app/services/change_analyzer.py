import asyncio
from typing import Dict, List, Any, Optional
from deepdiff import DeepDiff
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ChangeAnalyzer:
    """
    Analyzes JSON structure changes and classifies them.
    """

    def __init__(self):
        self.change_types = {
            "dictionary_item_added": "field_added",
            "dictionary_item_removed": "field_removed",
            "values_changed": "field_modified",
            "type_changes": "type_changed",
            "iterable_item_added": "array_item_added",
            "iterable_item_removed": "array_item_removed",
        }

    async def analyze(
        self,
        old_json: Dict,
        new_json: Dict,
        input_json: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Analyze differences between old and new JSON.

        Returns a dict with:
            changes, confidence, breaking (bool), breaking_changes (list),
            impact, recommendations, summary
        """

        # First-version case
        if not old_json:
            return {
                "changes": [{"type": "initial_version", "description": "First version created"}],
                "confidence": 1.0,
                "breaking": False,
                "breaking_changes": [],
                "impact": "none",
                "recommendations": ["Generate initial JOLT spec"],
                "summary": "Initial version",
            }

        # Perform deep diff
        diff = DeepDiff(old_json, new_json, ignore_order=True, verbose_level=2)

        # Classify changes
        changes: List[Dict[str, Any]] = []
        breaking_changes: List[str] = []

        for change_key, change_data in diff.items():
            change_type = self.change_types.get(change_key, "unknown")

            # dictionary_item_added -> usually a set of paths
            if change_key == "dictionary_item_added":
                # change_data could be a set/list of paths
                for path in change_data:
                    field_name = self._extract_field_name(path)
                    changes.append(
                        {
                            "type": "field_added",
                            "field": field_name,
                            "path": path,
                            "value": None,  # DeepDiff gives only path for added keys in some versions
                            "action_required": "Add mapping or default value",
                        }
                    )

            # dictionary_item_removed -> usually a set/list of paths
            elif change_key == "dictionary_item_removed":
                for path in change_data:
                    field_name = self._extract_field_name(path)
                    changes.append(
                        {
                            "type": "field_removed",
                            "field": field_name,
                            "path": path,
                            "action_required": "Remove mapping from JOLT",
                        }
                    )
                    breaking_changes.append(f"Field removed: {field_name}")

            # values_changed -> mapping path -> {old_value, new_value, ...}
            elif change_key == "values_changed":
                for path, value_change in change_data.items():
                    field_name = self._extract_field_name(path)
                    changes.append(
                        {
                            "type": "value_changed",
                            "field": field_name,
                            "path": path,
                            "old_value": value_change.get("old_value"),
                            "new_value": value_change.get("new_value"),
                            "action_required": "Verify if mapping logic needs update",
                        }
                    )

            # type_changes -> mapping path -> {old_type, new_type, ...}
            elif change_key == "type_changes":
                for path, type_change in change_data.items():
                    field_name = self._extract_field_name(path)
                    changes.append(
                        {
                            "type": "type_changed",
                            "field": field_name,
                            "path": path,
                            "old_type": type_change.get("old_type"),
                            "new_type": type_change.get("new_type"),
                            "action_required": "Add type conversion in JOLT",
                        }
                    )
                    breaking_changes.append(f"Type changed: {field_name}")

            # iterable item changes (arrays)
            elif change_key in ("iterable_item_added", "iterable_item_removed"):
                # change_data is usually a dict or list depending on DeepDiff version
                try:
                    # if mapping: path -> value(s)
                    for path, val in (change_data.items() if hasattr(change_data, "items") else enumerate(change_data)):
                        field_name = self._extract_field_name(path)
                        t = "array_item_added" if change_key == "iterable_item_added" else "array_item_removed"
                        changes.append(
                            {
                                "type": t,
                                "field": field_name,
                                "path": path,
                                "value": val,
                                "action_required": "Verify array handling in mapping",
                            }
                        )
                except Exception:
                    # fallback: iterate elements
                    for path in change_data:
                        field_name = self._extract_field_name(path)
                        t = "array_item_added" if change_key == "iterable_item_added" else "array_item_removed"
                        changes.append(
                            {
                                "type": t,
                                "field": field_name,
                                "path": path,
                                "action_required": "Verify array handling in mapping",
                            }
                        )

            else:
                # Unknown or less common DeepDiff keys: record minimally
                try:
                    for entry in change_data:
                        field_name = self._extract_field_name(entry)
                        changes.append(
                            {
                                "type": change_type,
                                "field": field_name,
                                "path": entry,
                                "action_required": "Manual review",
                            }
                        )
                except Exception:
                    # single value fallback
                    changes.append({"type": change_type, "detail": repr(change_data)})

        # Calculate confidence, impact, recommendations
        confidence = self._calculate_confidence(changes, breaking_changes, input_json, new_json)
        impact = self._determine_impact(changes, breaking_changes)
        recommendations = self._generate_recommendations(changes, breaking_changes, confidence)

        return {
            "changes": changes,
            "confidence": confidence,
            "breaking": len(breaking_changes) > 0,
            "breaking_changes": breaking_changes,
            "impact": impact,
            "recommendations": recommendations,
            "summary": self._generate_summary(changes),
        }

    def _extract_field_name(self, path: str) -> str:
        """Extract clean field name from DeepDiff path"""
        # Example: "root['address']['city']" -> "address.city"
        if not isinstance(path, str):
            try:
                path = str(path)
            except Exception:
                return ""
        path = path.replace("root", "").replace("'", "").replace("[", ".").replace("]", "")
        # Remove duplicate dots and leading/trailing dots
        while ".." in path:
            path = path.replace("..", ".")
        return path.strip(" .")

    def _calculate_confidence(
        self,
        changes: List[Dict[str, Any]],
        breaking_changes: List[str],
        input_json: Optional[Dict],
        new_json: Dict,
    ) -> float:
        """
        Calculate confidence score for auto-update decision.
        """
        if not changes:
            return 1.0

        confidence = 1.0

        # Penalty for breaking changes
        if breaking_changes:
            confidence -= 0.3

        # Identify complex vs simple changes
        complex_change_types = {"type_changed", "structure_changed", "array_modified"}
        simple_change_types = {"field_added", "field_removed", "field_renamed", "value_changed"}

        complex_count = sum(1 for c in changes if c.get("type") in complex_change_types)
        simple_count = sum(1 for c in changes if c.get("type") in simple_change_types)

        if complex_count > 3:
            confidence -= 0.25
        elif complex_count > 1:
            confidence -= 0.15

        total_changes = len(changes)
        if total_changes > 10:
            confidence -= 0.2
        elif total_changes > 5:
            confidence -= 0.1

        # If input_json supplied, check overlap
        if input_json:
            input_fields = set(self._get_all_field_names(input_json))
            target_fields = set(self._get_all_field_names(new_json))
            total_target_fields = len(target_fields)
            if total_target_fields > 0:
                matching_fields = len(input_fields & target_fields)
                match_ratio = matching_fields / total_target_fields
                if match_ratio < 0.5:
                    confidence -= 0.2

        # Clamp
        return max(0.0, min(1.0, confidence))

    def _get_all_field_names(self, json_obj: Dict, prefix: str = "") -> List[str]:
        """Recursively get all field names from nested JSON (lowercased)"""
        fields: List[str] = []
        if not isinstance(json_obj, dict):
            return fields

        for key, value in json_obj.items():
            field_path = f"{prefix}.{key}" if prefix else key
            fields.append(field_path.lower())
            if isinstance(value, dict):
                fields.extend(self._get_all_field_names(value, field_path))
        return fields

    def _determine_impact(self, changes: List[Dict[str, Any]], breaking_changes: List[str]) -> str:
        """Determine overall impact level"""
        if breaking_changes:
            return "high"

        total_changes = len(changes)
        complex_changes = sum(1 for c in changes if c.get("type") in {"type_changed", "structure_changed"})

        if total_changes > 10 or complex_changes > 3:
            return "high"
        elif total_changes > 5 or complex_changes > 1:
            return "medium"
        else:
            return "low"

    def _generate_recommendations(
        self, changes: List[Dict[str, Any]], breaking_changes: List[str], confidence: float
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations: List[str] = []

        if breaking_changes:
            recommendations.append("⚠️ Breaking changes detected - review carefully before deploying")
            recommendations.append("Consider versioning API if this affects external consumers")

        if confidence < 0.7:
            recommendations.append("Low confidence score - manual review recommended")
            recommendations.append("Test with production data before deployment")

        change_types = {c.get("type") for c in changes if c.get("type")}

        if "type_changed" in change_types:
            recommendations.append("Type conversions detected - validate data compatibility")

        if "field_added" in change_types:
            recommendations.append("New fields added - ensure input sources are available or set defaults")

        if "field_removed" in change_types:
            recommendations.append("Fields removed - verify dependent systems won't break")

        if len(changes) > 10:
            recommendations.append("Many changes detected - consider splitting into multiple releases")

        return recommendations or ["Changes look safe for auto-update"]

    def _generate_summary(self, changes: List[Dict[str, Any]]) -> str:
        """Generate human-readable summary"""
        if not changes:
            return "No changes detected"

        summary_parts: List[str] = []

        added = sum(1 for c in changes if c.get("type") == "field_added")
        removed = sum(1 for c in changes if c.get("type") == "field_removed")
        modified = sum(1 for c in changes if c.get("type") in {"value_changed", "type_changed"})

        if added:
            summary_parts.append(f"{added} field{'s' if added > 1 else ''} added")
        if removed:
            summary_parts.append(f"{removed} field{'s' if removed > 1 else ''} removed")
        if modified:
            summary_parts.append(f"{modified} field{'s' if modified > 1 else ''} modified")

        return ", ".join(summary_parts)
