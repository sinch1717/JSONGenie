"""
jolt_prompts.py
Prompt templates for AI-powered JSON transformation and JOLT generation
"""

# --- JOLT Generation Prompt ---
JOLT_GENERATION_PROMPT = """
You are an expert in JOLT (JSON to JSON transformation language) for fintech systems.

Given the following Input JSON and Target JSON, generate a valid JOLT transformation specification.

INPUT JSON:
{input_json}

TARGET JSON:
{target_json}

Provide a detailed analysis in JSON format:

{{
  "field_mappings": [
    {{
      "source_field": "path.to.field",
      "target_field": "path.to.target",
      "transformation_type": "direct|concat|split|format|calculate",
      "complexity": "simple|medium|complex"
    }}
  ],
  "structural_changes": [
    "Description of major structural differences"
  ],
  "data_transformations": [
    "List of value transformations needed"
  ],
  "unmapped_fields": {{
    "source_only": ["fields only in source"],
    "target_only": ["fields only in target"]
  }},
  "complexity_score": 0.0,
  "recommendations": [
    "Suggestions for handling the transformation"
  ]
}}
"""

# --- Transformation Analysis Prompt ---
TRANSFORMATION_ANALYSIS_PROMPT = """
Analyze the transformation required between these two JSON structures:

INPUT JSON:
{input_json}

TARGET JSON:
{target_json}

Return a step-by-step analysis highlighting:
1. Structural differences
2. Field-level mapping suggestions
3. Value transformations required
4. Complexity assessment
"""

# --- Natural Language Prompt ---
NATURAL_LANGUAGE_PROMPT = """
You are a fintech data transformation assistant. Convert the user's natural language request into a JSON transformation.

INPUT JSON:
{input_json}

USER REQUEST:
{user_prompt}

USE CASE: {use_case}

INSTRUCTIONS:
1. Understand the user's intent from their natural language description
2. Generate the appropriate output JSON structure
3. Create a JOLT specification if the transformation is complex
4. Provide step-by-step explanation of the transformation

For fintech use cases, be aware of:
- KYC: Identity verification, address, documents (PAN, Aadhaar, Passport)
- Loan: Applicant details, loan amount, tenure, interest rate, EMI
- Transaction: Transaction ID, amount, currency, accounts, timestamp, status
- Payment: Payment method, amount, currency, merchant, status

Return JSON in this format:
{{
  "output_json": {{}},
  "jolt_spec": [],
  "steps": [],
  "confidence": 0.95
}}
"""
