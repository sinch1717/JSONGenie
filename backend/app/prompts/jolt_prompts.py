"""
Prompt templates for AI-powered JSON transformation and JOLT generation
"""

JOLT_GENERATION_PROMPT = """
You are an expert in JOLT (JSON to JSON transformation language) for fintech systems.

Given the following Input JSON and Target JSON, generate a valid JOLT transformation specification.

INPUT JSON:
{input_json}

TARGET JSON:
{target_json}

ADDITIONAL CONTEXT:
{description}

REQUIREMENTS:
1. Generate a valid JOLT specification that transforms the input to match the target structure
2. Use appropriate JOLT operations: shift, default, remove, modify-overwrite-beta
3. Handle nested objects and arrays correctly
4. Preserve data types (strings, numbers, booleans)
5. For fintech data, be extra careful with:
   - Amount/currency fields
   - Date/timestamp formats
   - Account numbers and IDs
   - Status codes and enums

JOLT OPERATIONS GUIDE:
- "shift": Restructure and move data (most common)
- "default": Add default values for missing fields
- "remove": Delete unwanted fields
- "modify-overwrite-beta": Transform values (concat, split, math operations)

Return ONLY a valid JSON array containing JOLT operations. No explanations.

Example format:
[
  {{
    "operation": "shift",
    "spec": {{
      "field1": "newField1",
      "nested": {{
        "field2": "newNested.field2"
      }}
    }}
  }}
]
"""


TRANSFORMATION_ANALYSIS_PROMPT = """
Analyze the transformation required between these two JSON structures:

INPUT JSON:
{input_json}

TARGET JSON:
{target_json