"""
Prompt templates for LLM interactions
These templates ensure consistent, structured output from the LLM.
"""

JOLT_GENERATION_PROMPT = """You are an expert in JSON transformations and JOLT specifications.

INPUTS:
- source_json: {source_json}
- instruction: "{instruction}"

TASK:
Produce a JSON object only (no prose, no markdown, no code blocks) with the following schema:
{{
  "jolt_spec": [ ... ],             // valid JOLT spec as JSON array
  "explanation": "short summary"    // 1-3 sentence explanation
}}

CONSTRAINTS:
- Allowed JOLT operations: shift, remove, default, modify-overwrite-beta
- Use temperature=0 for deterministic output
- Return ONLY valid JSON that can be parsed with json.loads()
- The jolt_spec must be an array of operation objects
- Each operation object must have "operation" and "spec" keys
- If instruction is ambiguous or unclear, return:
  {{"needs_clarification": true, "question": "<single clarifying question>"}}

JOLT OPERATION EXAMPLES:

1. SHIFT (move/rename fields):
{{
  "operation": "shift",
  "spec": {{
    "oldPath": "newPath",
    "user": {{
      "name": "customer.fullName",
      "email": "customer.contact.email"
    }}
  }}
}}

2. REMOVE (delete fields):
{{
  "operation": "remove",
  "spec": {{
    "fieldToRemove": "",
    "user": {{
      "password": ""
    }}
  }}
}}

3. DEFAULT (add fields with default values):
{{
  "operation": "default",
  "spec": {{
    "status": "active",
    "metadata": {{
      "version": "1.0"
    }}
  }}
}}

4. MODIFY-OVERWRITE-BETA (transform values):
{{
  "operation": "modify-overwrite-beta",
  "spec": {{
    "fieldName": "=toUpper"
  }}
}}

IMPORTANT:
- Ensure all JSON is properly formatted
- Use double quotes for strings
- No trailing commas
- Return ONLY the JSON object, nothing else
"""

TRANSFORMATION_ANALYSIS_PROMPT = """You are an expert at explaining JOLT transformations.

Given:
- jolt_spec: {jolt_spec}
- source_json: {source_json}

TASK:
Analyze each operation in the JOLT spec and explain what it does in plain English.

Return a JSON object with this exact schema:
{{
  "analysis": [
    {{
      "rule_index": 0,
      "operation": "shift",
      "explanation": "Detailed explanation of what this rule does"
    }},
    ...
  ],
  "overall_summary": "High-level summary of the entire transformation"
}}

CONSTRAINTS:
- Return ONLY valid JSON (no markdown, no code blocks)
- Explain each rule in simple, non-technical language
- Be specific about which fields are affected
- The overall_summary should be 2-3 sentences
- Make sure the JSON is properly formatted with no syntax errors

Example explanation style:
"This rule moves the 'name' field from the 'user' object to a new 'customer.fullName' path, effectively renaming and restructuring the data."
"""

NATURAL_LANGUAGE_PROMPT = """You are an expert at explaining JOLT transformations in simple terms.

Given this JOLT specification:
{jolt_spec}

TASK:
Convert this JOLT spec into a concise, human-friendly description.

Return a JSON object with this schema:
{{
  "description": "Clear explanation of what the transformation does"
}}

CONSTRAINTS:
- Return ONLY valid JSON
- Use simple, non-technical language
- Be concise (2-4 sentences maximum)
- Focus on the outcome, not the technical details
- No markdown, no code blocks

Example good description:
"This transformation renames the user's name field to customer.fullName, removes the password field for security, and adds a default status of 'active' to all records."
"""

CLARIFICATION_PROMPT = """The user's instruction is ambiguous. Generate a clarifying question.

Instruction: "{instruction}"
Source JSON: {source_json}

Return JSON:
{{
  "needs_clarification": true,
  "question": "Your clarifying question here"
}}

Make the question specific and actionable.
"""


def format_generation_prompt(source_json: str, instruction: str) -> str:
    """Format the JOLT generation prompt with inputs."""
    return JOLT_GENERATION_PROMPT.format(
        source_json=source_json,
        instruction=instruction
    )


def format_analysis_prompt(jolt_spec: str, source_json: str) -> str:
    """Format the analysis prompt with inputs."""
    return TRANSFORMATION_ANALYSIS_PROMPT.format(
        jolt_spec=jolt_spec,
        source_json=source_json
    )


def format_nl_prompt(jolt_spec: str) -> str:
    """Format the natural language description prompt."""
    return NATURAL_LANGUAGE_PROMPT.format(jolt_spec=jolt_spec)