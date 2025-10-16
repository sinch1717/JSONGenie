import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // 30 seconds
})

// Request interceptor
api.interceptors.request.use(
  (config) => {
    console.log(`🚀 ${config.method.toUpperCase()} ${config.url}`)
    return config
  },
  (error) => {
    console.error('❌ Request error:', error)
    return Promise.reject(error)
  }
)

// Response interceptor
api.interceptors.response.use(
  (response) => {
    console.log(`✅ ${response.config.method.toUpperCase()} ${response.config.url}`)
    return response
  },
  (error) => {
    console.error('❌ Response error:', error.response?.data || error.message)
    return Promise.reject(error)
  }
)

/**
 * Generate JOLT specification from natural language
 * @param {Object} sourceJson - Source JSON object
 * @param {string} instruction - Natural language instruction
 * @param {Object} options - Optional parameters
 * @returns {Promise<Object>} Generation result
 */
export const generateJolt = async (sourceJson, instruction, options = {}) => {
  try {
    const response = await api.post('/api/generate', {
      source_json: sourceJson,
      instruction,
      options,
    })
    return response.data
  } catch (error) {
    throw new Error(error.response?.data?.message || 'Failed to generate JOLT spec')
  }
}

/**
 * Validate JOLT specification
 * @param {Array} joltSpec - JOLT specification
 * @param {Object} sampleJson - Sample JSON to test
 * @returns {Promise<Object>} Validation result
 */
export const validateJolt = async (joltSpec, sampleJson) => {
  try {
    const response = await api.post('/api/validate', {
      jolt_spec: joltSpec,
      sample_json: sampleJson,
    })
    return response.data
  } catch (error) {
    throw new Error(error.response?.data?.message || 'Failed to validate JOLT spec')
  }
}

/**
 * Analyze JOLT specification
 * @param {Array} joltSpec - JOLT specification
 * @param {Object} sourceJson - Source JSON for context
 * @returns {Promise<Object>} Analysis result
 */
export const analyzeJolt = async (joltSpec, sourceJson) => {
  try {
    const response = await api.post('/api/analyze', {
      jolt_spec: joltSpec,
      source_json: sourceJson,
    })
    return response.data
  } catch (error) {
    throw new Error(error.response?.data?.message || 'Failed to analyze JOLT spec')
  }
}

/**
 * Preview transformation
 * @param {Object} sourceJson - Source JSON
 * @param {Array} joltSpec - JOLT specification
 * @returns {Promise<Object>} Preview result
 */
export const previewTransformation = async (sourceJson, joltSpec) => {
  try {
    const response = await api.post('/api/preview', {
      source_json: sourceJson,
      jolt_spec: joltSpec,
    })
    return response.data
  } catch (error) {
    throw new Error(error.response?.data?.message || 'Failed to preview transformation')
  }
}

/**
 * Health check
 * @returns {Promise<Object>} Health status
 */
export const healthCheck = async () => {
  try {
    const response = await api.get('/health')
    return response.data
  } catch (error) {
    throw new Error('Health check failed')
  }
}

export default api