import express from 'express';
import geminiService from '../services/gemini.service.js';
import logger from '../utils/logger.js';

const router = express.Router();

/**
 * POST /gemini/analyze-json
 * Analyze JSON structure and provide insights
 */
router.post('/analyze-json', async (req, res, next) => {
  try {
    const { input_json, target_json } = req.body;

    if (!input_json) {
      return res.status(400).json({
        success: false,
        error: 'input_json is required'
      });
    }

    logger.info('Analyzing JSON structure...');
    const analysis = await geminiService.analyzeJSON(input_json, target_json);

    res.json({
      success: true,
      analysis: analysis,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    next(error);
  }
});

/**
 * POST /gemini/explain-mapping
 * Explain field mappings in natural language
 */
router.post('/explain-mapping', async (req, res, next) => {
  try {
    const { input_json, target_json, jolt_spec } = req.body;

    if (!input_json || !target_json) {
      return res.status(400).json({
        success: false,
        error: 'input_json and target_json are required'
      });
    }

    logger.info('Generating mapping explanation...');
    const explanation = await geminiService.explainMapping(
      input_json,
      target_json,
      jolt_spec
    );

    res.json({
      success: true,
      ...explanation
    });
  } catch (error) {
    next(error);
  }
});

/**
 * POST /gemini/suggest-improvements
 * Suggest improvements for JOLT specification
 */
router.post('/suggest-improvements', async (req, res, next) => {
  try {
    const { jolt_spec, context } = req.body;

    if (!jolt_spec) {
      return res.status(400).json({
        success: false,
        error: 'jolt_spec is required'
      });
    }

    logger.info('Generating improvement suggestions...');
    const suggestions = await geminiService.suggestImprovements(
      jolt_spec,
      context || {}
    );

    res.json({
      success: true,
      suggestions: suggestions,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    next(error);
  }
});

/**
 * POST /gemini/validate-transformation
 * Validate transformation output
 */
router.post('/validate-transformation', async (req, res, next) => {
  try {
    const { input_json, output_json, expected_output } = req.body;

    if (!input_json || !output_json || !expected_output) {
      return res.status(400).json({
        success: false,
        error: 'input_json, output_json, and expected_output are required'
      });
    }

    logger.info('Validating transformation...');
    const validation = await geminiService.validateTransformation(
      input_json,
      output_json,
      expected_output
    );

    res.json({
      success: true,
      validation: validation,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    next(error);
  }
});

/**
 * POST /gemini/describe-jolt
 * Generate natural language description of JOLT spec
 */
router.post('/describe-jolt', async (req, res, next) => {
  try {
    const { jolt_spec } = req.body;

    if (!jolt_spec) {
      return res.status(400).json({
        success: false,
        error: 'jolt_spec is required'
      });
    }

    logger.info('Generating JOLT description...');
    const description = await geminiService.describeJOLT(jolt_spec);

    res.json({
      success: true,
      ...description
    });
  } catch (error) {
    next(error);
  }
});

/**
 * GET /gemini/test
 * Test Gemini connection
 */
router.get('/test', async (req, res, next) => {
  try {
    const testPrompt = 'Say "Gemini connection successful!" if you can read this.';
    
    const result = await geminiService.model.generateContent(testPrompt);
    const response = await result.response;
    const text = response.text();

    res.json({
      success: true,
      message: 'Gemini API is working',
      response: text,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    next(error);
  }
});

export default router;