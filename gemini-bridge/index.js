import express from 'express'
import cors from 'cors'
import dotenv from 'dotenv'
import { GoogleGenerativeAI } from '@google/generative-ai'

// Load environment variables
dotenv.config()

const app = express()
const PORT = process.env.PORT || 3001

// Middleware
app.use(cors())
app.use(express.json({ limit: '50mb' }))

// Initialize Gemini AI
const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY)

// Logger middleware
app.use((req, res, next) => {
  console.log(`[${new Date().toISOString()}] ${req.method} ${req.path}`)
  next()
})

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ 
    status: 'ok', 
    service: 'gemini-bridge',
    timestamp: new Date().toISOString() 
  })
})

// Analyze JSON transformation
app.post('/gemini/analyze-json', async (req, res) => {
  try {
    const { input, target, jolt_spec } = req.body

    if (!input || !target) {
      return res.status(400).json({ error: 'Input and target JSON are required' })
    }

    const model = genAI.getGenerativeModel({ model: 'gemini-pro' })

    const prompt = `
You are a JSON transformation expert. Analyze the following JSON transformation:

INPUT JSON:
${JSON.stringify(input, null, 2)}

TARGET JSON:
${JSON.stringify(target, null, 2)}

${jolt_spec ? `JOLT SPECIFICATION:
${JSON.stringify(jolt_spec, null, 2)}` : ''}

Please provide:
1. A summary of the transformation
2. Key changes and mappings
3. Potential issues or edge cases
4. Suggestions for improvement

Format your response as JSON with these fields: summary, mappings, issues, suggestions.
`

    const result = await model.generateContent(prompt)
    const response = await result.response
    const text = response.text()

    // Try to parse as JSON, fallback to structured text
    let analysis
    try {
      analysis = JSON.parse(text)
    } catch {
      analysis = {
        summary: text,
        mappings: [],
        issues: [],
        suggestions: []
      }
    }

    res.json({ success: true, analysis })
  } catch (error) {
    console.error('[Gemini Error]', error)
    res.status(500).json({ 
      error: 'Failed to analyze JSON',
      message: error.message 
    })
  }
})

// Explain specific mapping
app.post('/gemini/explain-mapping', async (req, res) => {
  try {
    const { jolt_spec, input_path, output_path } = req.body

    if (!jolt_spec) {
      return res.status(400).json({ error: 'JOLT specification is required' })
    }

    const model = genAI.getGenerativeModel({ model: 'gemini-pro' })

    const prompt = `
You are a JOLT transformation expert. Explain the following mapping:

JOLT SPECIFICATION:
${JSON.stringify(jolt_spec, null, 2)}

${input_path ? `INPUT PATH: ${input_path}` : ''}
${output_path ? `OUTPUT PATH: ${output_path}` : ''}

Please explain:
1. What this transformation does
2. How the input is mapped to the output
3. Any special operations or functions used
4. Expected behavior with different input types

Provide a clear, concise explanation suitable for developers.
`

    const result = await model.generateContent(prompt)
    const response = await result.response
    const explanation = response.text()

    res.json({ success: true, explanation })
  } catch (error) {
    console.error('[Gemini Error]', error)
    res.status(500).json({ 
      error: 'Failed to explain mapping',
      message: error.message 
    })
  }
})

// Suggest transformations
app.post('/gemini/suggest-transformations', async (req, res) => {
  try {
    const { input, description } = req.body

    if (!input || !description) {
      return res.status(400).json({ error: 'Input JSON and description are required' })
    }

    const model = genAI.getGenerativeModel({ model: 'gemini-pro' })

    const prompt = `
You are a JSON transformation expert. Given this input JSON and desired transformation:

INPUT JSON:
${JSON.stringify(input, null, 2)}

DESIRED TRANSFORMATION:
${description}

Please suggest:
1. A target JSON structure that matches the description
2. A JOLT specification to achieve this transformation
3. Alternative approaches if applicable
4. Any assumptions or considerations

Format your response as JSON with these fields: target, jolt_spec, alternatives, notes.
`

    const result = await model.generateContent(prompt)
    const response = await result.response
    const text = response.text()

    // Try to parse as JSON, fallback to structured text
    let suggestions
    try {
      suggestions = JSON.parse(text)
    } catch {
      suggestions = {
        target: {},
        jolt_spec: [],
        alternatives: [],
        notes: text
      }
    }

    res.json({ success: true, suggestions })
  } catch (error) {
    console.error('[Gemini Error]', error)
    res.status(500).json({ 
      error: 'Failed to generate suggestions',
      message: error.message 
    })
  }
})

// Compare transformations
app.post('/gemini/compare-transformations', async (req, res) => {
  try {
    const { spec1, spec2, input } = req.body

    if (!spec1 || !spec2) {
      return res.status(400).json({ error: 'Two JOLT specifications are required' })
    }

    const model = genAI.getGenerativeModel({ model: 'gemini-pro' })

    const prompt = `
Compare these two JOLT transformation specifications:

SPECIFICATION 1:
${JSON.stringify(spec1, null, 2)}

SPECIFICATION 2:
${JSON.stringify(spec2, null, 2)}

${input ? `TEST INPUT:
${JSON.stringify(input, null, 2)}` : ''}

Please provide:
1. Key differences between the specifications
2. Performance implications
3. Which one is more appropriate and why
4. Potential issues with each approach

Format as JSON with: differences, performance, recommendation, issues.
`

    const result = await model.generateContent(prompt)
    const response = await result.response
    const text = response.text()

    let comparison
    try {
      comparison = JSON.parse(text)
    } catch {
      comparison = {
        differences: [],
        performance: text,
        recommendation: '',
        issues: []
      }
    }

    res.json({ success: true, comparison })
  } catch (error) {
    console.error('[Gemini Error]', error)
    res.status(500).json({ 
      error: 'Failed to compare transformations',
      message: error.message 
    })
  }
})

// Generate test cases
app.post('/gemini/generate-tests', async (req, res) => {
  try {
    const { jolt_spec, input_schema } = req.body

    if (!jolt_spec) {
      return res.status(400).json({ error: 'JOLT specification is required' })
    }

    const model = genAI.getGenerativeModel({ model: 'gemini-pro' })

    const prompt = `
Generate comprehensive test cases for this JOLT transformation:

JOLT SPECIFICATION:
${JSON.stringify(jolt_spec, null, 2)}

${input_schema ? `INPUT SCHEMA:
${JSON.stringify(input_schema, null, 2)}` : ''}

Generate:
1. Happy path test cases
2. Edge cases (null, empty, missing fields)
3. Error cases (invalid data)
4. Performance test scenarios

Format as JSON with: happy_path, edge_cases, error_cases, performance_tests.
Each test should have: name, input, expected_output, description.
`

    const result = await model.generateContent(prompt)
    const response = await result.response
    const text = response.text()

    let tests
    try {
      tests = JSON.parse(text)
    } catch {
      tests = {
        happy_path: [],
        edge_cases: [],
        error_cases: [],
        performance_tests: [],
        raw_response: text
      }
    }

    res.json({ success: true, tests })
  } catch (error) {
    console.error('[Gemini Error]', error)
    res.status(500).json({ 
      error: 'Failed to generate tests',
      message: error.message 
    })
  }
})

// Error handling middleware
app.use((err, req, res, next) => {
  console.error('[Error]', err)
  res.status(500).json({ 
    error: 'Internal server error',
    message: err.message 
  })
})

// 404 handler
app.use((req, res) => {
  res.status(404).json({ error: 'Endpoint not found' })
})

// Start server
app.listen(PORT, () => {
  console.log(`🌉 Gemini Bridge running on http://localhost:${PORT}`)
  console.log(`📊 Health check: http://localhost:${PORT}/health`)
  
  if (!process.env.GEMINI_API_KEY) {
    console.warn('⚠️  WARNING: GEMINI_API_KEY not set in environment variables')
  }
})

export default app;