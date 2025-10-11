import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000/api'
const GEMINI_BRIDGE_BASE = import.meta.env.VITE_GEMINI_BASE || 'http://localhost:3001'

// Create axios instance with default config
const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

const geminiBridgeClient = axios.create({
  baseURL: GEMINI_BRIDGE_BASE,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for logging
apiClient.interceptors.request.use(
  (config) => {
    console.log(`[API Request] ${config.method.toUpperCase()} ${config.url}`)
    return config
  },
  (error) => {
    console.error('[API Request Error]', error)
    return Promise.reject(error)
  }
)

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => {
    console.log(`[API Response] ${response.config.url} - ${response.status}`)
    return response
  },
  (error) => {
    console.error('[API Response Error]', error.response?.data || error.message)
    return Promise.reject(error)
  }
)

// API Methods
export const api = {
  // Transformation endpoints
  async generateJolt(inputJSON, targetJSON) {
    return apiClient.post('/transform/generate-jolt', {
      input: inputJSON,
      target: targetJSON,
    })
  },

  async applyTransformation(inputJSON, joltSpec) {
    return apiClient.post('/transform/apply', {
      input: inputJSON,
      jolt_spec: joltSpec,
    })
  },

  async validateJolt(joltSpec) {
    return apiClient.post('/transform/validate', {
      jolt_spec: joltSpec,
    })
  },

  async getHistory(limit = 50) {
    return apiClient.get('/transform/history', {
      params: { limit },
    })
  },

  // File management endpoints
  async uploadFile(file) {
    const formData = new FormData()
    formData.append('file', file)

    return apiClient.post('/files/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
  },

  async listFiles(directory = 'inputs') {
    return apiClient.get('/files/list', {
      params: { directory },
    })
  },

  async getFileContent(filename, directory = 'inputs') {
    return apiClient.get('/files/content', {
      params: { filename, directory },
    })
  },

  async deleteFile(filename, directory = 'inputs') {
    return apiClient.delete('/files/delete', {
      params: { filename, directory },
    })
  },

  // Status endpoint
  async getStatus() {
    return apiClient.get('/status')
  },

  // Gemini Bridge endpoints
  async analyzeJSON(inputJSON, targetJSON, joltSpec) {
    return geminiBridgeClient.post('/gemini/analyze-json', {
      input: inputJSON,
      target: targetJSON,
      jolt_spec: joltSpec,
    })
  },

  async explainMapping(joltSpec, inputPath, outputPath) {
    return geminiBridgeClient.post('/gemini/explain-mapping', {
      jolt_spec: joltSpec,
      input_path: inputPath,
      output_path: outputPath,
    })
  },

  async suggestTransformations(inputJSON, description) {
    return geminiBridgeClient.post('/gemini/suggest-transformations', {
      input: inputJSON,
      description,
    })
  },
}

// WebSocket connection helper
export const createWebSocket = (url) => {
  const ws = new WebSocket(url)

  ws.addEventListener('open', () => {
    console.log('[WebSocket] Connected to', url)
  })

  ws.addEventListener('close', () => {
    console.log('[WebSocket] Disconnected from', url)
  })

  ws.addEventListener('error', (error) => {
    console.error('[WebSocket] Error:', error)
  })

  return ws
}

// Helper function to handle file reading
export const readFileAsJSON = (file) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()

    reader.onload = (e) => {
      try {
        const json = JSON.parse(e.target.result)
        resolve(json)
      } catch (error) {
        reject(new Error('Invalid JSON file'))
      }
    }

    reader.onerror = () => {
      reject(new Error('Failed to read file'))
    }

    reader.readAsText(file)
  })
}

// Export default for convenience
export default api