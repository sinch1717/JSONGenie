import { GoogleGenerativeAI } from '@google/generative-ai';
import { geminiConfig } from '../config/gemini.config.js';
import logger from '../utils/logger.js';

class GeminiService {
  constructor() {
    if (!geminiConfig.apiKey) {
      logger.error('Gemini API key not configured');
      throw new Error('GEMINI_API_KEY is required');
    }

    this.genAI = new GoogleGenerativeAI(geminiConfig.apiKey);
    this.model = this.genAI.getGenerativeModel({ 
      model: geminiConfig.model,
      generationConfig: geminiConfig.generationConfig,
      safetySettings: geminiConfig.safetySettings
    });
  }

  /**
   * Analyze JSON structure and provide insights
   */
  async analyzeJSON(inputJSON, targetJSON = null) {
    try {
      const prompt = this._buildAnalysisPrompt(inputJSON, targetJSON);
      
      logger.info('Sending analysis request to Gemini...');
      const result = await this.model.generateContent(prompt);
      const response = await result.response;
      const text = response.text();

      logger.info('Received response from Gemini');
      return this._parseJSONResponse(text);
    } catch (error) {
      logger.error('Gemini analysis failed:', error);
      throw new Error(`Gemini API error: ${error.message}`);
    }
  }

  /**
   * Explain field mapping in natural language
   */
  async explainMapping(inputJSON, targetJSON, joltSpec = null) {
    try {
      const prompt = this._buildExplanationPrompt(inputJSON, targetJSON, joltSpec);
      
      logger.info('Requesting mapping explanation from Gemini...');
      const result = await this.model.generateContent(prompt);
      const response = await result.response;
      const text = response.text();

      return {
        explanation: text,
        timestamp: new Date().toISOString()
      };
    } catch (error) {
      logger.error('Gemini explanation failed:', error);
      throw new Error(`Gemini API error: ${error.message}`);
    }
  }

  /**
   * Suggest improvements for transformation
   */
  async suggestImprovements(joltSpec, context = {}) {
    try {
      const prompt = this._buildImprovementPrompt(joltSpec, context);
      
      logger.info('Requesting improvement suggestions from Gemini...');
      const result = await this.model.generateContent(prompt);
      const response = await result.response;
      const text = response.text();

      return this._parseJSONResponse(text);
    } catch (error) {
      logger.error('Gemini improvement suggestions failed:', error);
      throw new Error(`Gemini API error: ${error.message}`);
    }
  }

  /**
   * Validate transformation logic
   */
  async validateTransformation(inputJSON, outputJSON, expectedOutput) {
    try {
      const prompt = this._buildValidationPrompt(inputJSON, outputJSON, expectedOutput);
      
      logger.info('Requesting validation from Gemini...');
      const result = await this.model.generateContent(prompt);
      const response = await result.response;
      const text = response.text();

      return this._parseJSONResponse(text);
    } catch (error) {
      logger.error('Gemini validation failed:', error);
      throw new Error(`Gemini API error: ${error.message}`);
    }
  }

  /**
   * Generate natural language description of JOLT spec
   */
  async describeJOLT(joltSpec) {
    try {
      const prompt = `Explain this JOLT transformation specification in simple, non-technical language:

${JSON.stringify(joltSpec, null, 2)}

Provide a clear explanation of:
1. What data transformations are being performed
2. Which fields are being mapped
3. Any data manipulations or calculations
4. The overall purpose of this transformation

Keep it concise and easy to understand for non-developers.`;

      logger.info('Requesting JOLT description from Gemini...');
      const result = await this.model.generateContent(prompt);
      const response = await result.response;
      const text = response.text();

      return {
        description: text,
        timestamp: new Date().toISOString()
      };
    } catch (error) {
      logger.error('Gemini JOLT description failed:', error);
      throw new Error(`Gemini API error: ${error.message}`);
    }
  }

  // Private helper methods

  _buildAnalysisPrompt(inputJSON, targetJSON) {
    if (targetJSON) {
      return `Analyze the following JSON transformation requirements:

INPUT JSON:
${JSON.stringify(inputJSON, null, 2)}

TARGET JSON:
${JSON.stringify(targetJSON, null, 2)}

Provide a detailed analysis in JSON format:
{
  "structural_differences": ["list of key structural changes"],
  "field_mappings": [
    {
      "source": "source.field.path",
      "target": "target.field.path",
      "transformation_needed": "description"
    }
  ],
  "complexity": "low|medium|high",
  "recommendations": ["list of recommendations"],
  "potential_issues": ["list of potential issues"],
  "estimated_confidence": 0.95
}

Return ONLY valid JSON, no explanations outside the JSON structure.`;
    } else {
      return `Analyze this JSON structure and provide insights:

${JSON.stringify(inputJSON, null, 2)}

Provide analysis in JSON format:
{
  "structure_type": "flat|nested|complex",
  "field_count": number,
  "nested_levels": number,
  "data_types": ["list of data types found"],
  "potential_use_cases": ["list of potential use cases"],
  "quality_score": 0.95,
  "recommendations": ["list of recommendations"]
}

Return ONLY valid JSON.`;
    }
  }

  _buildExplanationPrompt(inputJSON, targetJSON, joltSpec) {
    let prompt = `Explain in simple, clear language how this JSON transformation works:

INPUT STRUCTURE:
${JSON.stringify(inputJSON, null, 2)}

TARGET STRUCTURE:
${JSON.stringify(targetJSON, null, 2)}`;

    if (joltSpec) {
      prompt += `

JOLT SPECIFICATION:
${JSON.stringify(joltSpec, null, 2)}`;
    }

    prompt += `

Provide a clear explanation that:
1. Describes what data is being transformed
2. Explains field mappings in plain English
3. Highlights any data type conversions
4. Notes any data that's added or removed
5. Explains the business logic behind the transformation

Keep it concise but comprehensive. Use simple language suitable for non-technical stakeholders.`;

    return prompt;
  }

  _buildImprovementPrompt(joltSpec, context) {
    return `Review this JOLT transformation specification and suggest improvements:

JOLT SPEC:
${JSON.stringify(joltSpec, null, 2)}

CONTEXT:
${JSON.stringify(context, null, 2)}

Analyze for:
1. Performance optimization opportunities
2. Simplification possibilities
3. Best practice violations
4. Potential edge cases not handled
5. Maintainability improvements

Provide suggestions in JSON format:
{
  "performance_improvements": ["list of performance suggestions"],
  "simplification_opportunities": ["list of simplification ideas"],
  "best_practices": ["list of best practice recommendations"],
  "edge_cases": ["list of edge cases to consider"],
  "overall_score": 0.85,
  "priority_actions": ["list of priority improvements"]
}

Return ONLY valid JSON.`;
  }

  _buildValidationPrompt(inputJSON, outputJSON, expectedOutput) {
    return `Validate this JSON transformation:

INPUT:
${JSON.stringify(inputJSON, null, 2)}

ACTUAL OUTPUT:
${JSON.stringify(outputJSON, null, 2)}

EXPECTED OUTPUT:
${JSON.stringify(expectedOutput, null, 2)}

Compare the actual output with expected output and provide validation results in JSON format:
{
  "is_valid": true|false,
  "accuracy_score": 0.95,
  "matching_fields": ["list of correctly transformed fields"],
  "mismatched_fields": [
    {
      "field": "field.path",
      "expected": "expected value",
      "actual": "actual value",
      "severity": "critical|warning|info"
    }
  ],
  "missing_fields": ["list of fields in expected but not in actual"],
  "extra_fields": ["list of fields in actual but not in expected"],
  "recommendations": ["list of recommendations to fix issues"]
}

Return ONLY valid JSON.`;
  }

  _parseJSONResponse(text) {
    try {
      // Try direct parse
      return JSON.parse(text);
    } catch (error) {
      // Try to extract JSON from markdown code blocks
      const jsonMatch = text.match(/```json\s*([\s\S]*?)\s*```/) || 
                       text.match(/```\s*([\s\S]*?)\s*```/);
      
      if (jsonMatch) {
        try {
          return JSON.parse(jsonMatch[1]);
        } catch (e) {
          logger.warn('Failed to parse JSON from code block');
        }
      }

      // Try to find JSON object in text
      const objectMatch = text.match(/\{[\s\S]*\}/);
      if (objectMatch) {
        try {
          return JSON.parse(objectMatch[0]);
        } catch (e) {
          logger.warn('Failed to parse JSON object from text');
        }
      }

      // If all parsing fails, return as plain text
      logger.warn('Could not parse JSON, returning as text');
      return { text: text };
    }
  }
}

export default new GeminiService();