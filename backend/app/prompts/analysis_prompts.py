"""
analysis_prompts.py
Prompt templates for analyzing JSON transformations and providing insights
"""

def get_analysis_prompt(input_json: str, target_json: str) -> str:
    return f"""You are an expert in analyzing JSON transformations for fintech data.

Input JSON:
{input_json}

Target JSON:
{target_json}

Generate a detailed analysis JSON with the following information:

{{
  "structural_analysis": {{
    "field_count": {{
      "input": 0,
      "target": 0,
      "common": 0
    }},
    "nesting_depth": {{
      "input": 0,
      "target": 0
    }},
    "array_fields": {{
      "input": [],
      "target": []
    }}
  }},
  "field_analysis": {{
    "added_fields": [],
    "removed_fields": [],
    "modified_fields": [
      {{
        "field": "path.to.field",
        "input_type": "string/number/etc",
        "target_type": "string/number/etc",
        "transformation_needed": "description"
      }}
    ]
  }},
  "data_types": {{
    "numeric_fields": [],
    "string_fields": [],
    "boolean_fields": [],
    "date_fields": [],
    "enum_fields": []
  }},
  "complexity_assessment": {{
    "score": 0.0,
    "factors": [
      "List of factors affecting complexity"
    ],
    "recommendations": [
      "List of recommendations"
    ]
  }},
  "special_cases": {{
    "fintech_fields": {{
      "kyc": [],
      "loan": [],
      "transaction": [],
      "payment": []
    }},
    "validation_rules": [
      {{
        "field": "path.to.field",
        "rule": "validation rule",
        "pattern": "regex pattern if applicable"
      }}
    ]
  }}
}}

Be thorough in identifying field mappings and transformations needed.
Focus on fintech-specific fields and their requirements.
Provide actionable recommendations for implementing the transformation.
"""

def get_validation_prompt(jolt_spec: str, input_json: str) -> str:
    return f"""You are a JOLT specification validator.
Analyze this JOLT specification and input data to ensure it will work correctly.

JOLT Specification:
{jolt_spec}

Sample Input:
{input_json}

Provide a validation report in this format:

{{
  "validation_result": {{
    "is_valid": true/false,
    "errors": [],
    "warnings": [],
    "suggestions": []
  }},
  "jolt_analysis": {{
    "operations": [
      {{
        "type": "operation type",
        "field_count": 0,
        "potential_issues": []
      }}
    ],
    "complexity": {{
      "score": 0.0,
      "factors": []
    }}
  }},
  "test_scenarios": [
    {{
      "description": "test case description",
      "sample_input": {{}},
      "expected_output": {{}}
    }}
  ],
  "best_practices": [
    "List of best practice recommendations"
  ]
}}

Check for:
1. Valid JOLT syntax and operation types
2. Complete field mappings
3. Edge cases and error handling
4. Optimization opportunities
5. Fintech-specific considerations
"""

def get_improvement_prompt(jolt_spec: str, context: str) -> str:
    return f"""You are a JOLT optimization expert.
Analyze this JOLT specification and suggest improvements.

Current JOLT Specification:
{jolt_spec}

Context:
{context}

Provide improvement suggestions in this format:

{{
  "analysis": {{
    "current_complexity": 0.0,
    "bottlenecks": [],
    "unused_operations": [],
    "redundant_mappings": []
  }},
  "improvements": [
    {{
      "type": "improvement type",
      "description": "what to improve",
      "suggestion": "how to improve",
      "benefit": "expected benefit",
      "priority": "high/medium/low"
    }}
  ],
  "optimized_spec": [],
  "impact": {{
    "performance": "expected impact",
    "maintainability": "impact on maintenance",
    "reliability": "impact on reliability"
  }},
  "migration_steps": [
    "Steps to implement improvements"
  ]
}}

Focus on:
1. Reducing complexity
2. Improving performance
3. Enhancing maintainability
4. Following best practices
5. Handling edge cases better
"""
