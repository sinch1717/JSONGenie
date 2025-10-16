import React, { useState, useEffect } from 'react'
import JsonEditor from '@/components/JsonEditor'
import JoltViewer from '@/components/JoltViewer'
import ResultPanel from '@/components/ResultPanel'
import InstructionInput from '@/components/InstructionInput'
import TemplateSelector from '@/components/TemplateSelector'
import { Button } from '@/components/ui/Button'
import { Alert, AlertDescription } from '@/components/ui/Alert'
import {
  generateJolt,
  validateJolt,
  analyzeJolt,
  previewTransformation,
  healthCheck,
} from '@/services/api'
import { parseJson, formatJson, sampleInstructions } from '@/lib/utils'
import { toast } from 'sonner'
import {
  Play,
  Search,
  FileJson,
  Github,
  Book,
  CheckCircle2,
  XCircle,
} from 'lucide-react'

const EditorPage = () => {
  const [sourceJson, setSourceJson] = useState('{\n  "name": "Alice",\n  "email": "alice@example.com"\n}')
  const [instruction, setInstruction] = useState('')
  const [joltSpec, setJoltSpec] = useState('[]')
  const [transformedOutput, setTransformedOutput] = useState(null)
  const [explanation, setExplanation] = useState('')
  const [analysis, setAnalysis] = useState(null)
  const [errors, setErrors] = useState([])

  const [generating, setGenerating] = useState(false)
  const [validating, setValidating] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [previewing, setPreviewing] = useState(false)

  const [isValid, setIsValid] = useState(null)
  const [validationErrors, setValidationErrors] = useState([])

  const [showTemplateSelector, setShowTemplateSelector] = useState(false)
  const [backendStatus, setBackendStatus] = useState('unknown')

  useEffect(() => {
    checkBackendHealth()
  }, [])

  const checkBackendHealth = async () => {
    try {
      await healthCheck()
      setBackendStatus('online')
      toast.success('Connected to backend')
    } catch (error) {
      setBackendStatus('offline')
      toast.error('Backend is offline. Please start the backend server.')
    }
  }

  const handleGenerate = async () => {
    if (!instruction.trim()) {
      toast.error('Please enter an instruction')
      return
    }

    try {
      setGenerating(true)
      setErrors([])
      setAnalysis(null)

      const parsedSource = parseJson(sourceJson)
      const result = await generateJolt(parsedSource, instruction, { run_preview: true })

      if (result.needs_clarification) {
        toast.warning(result.clarification_question, { duration: 5000 })
        return
      }

      const formattedSpec = formatJson(result.jolt_spec)
      setJoltSpec(formattedSpec)
      setExplanation(result.explanation)

      if (result.transformed_output) {
        setTransformedOutput(result.transformed_output)
      }

      setIsValid(true)
      setValidationErrors([])
      toast.success('JOLT spec generated successfully!')
    } catch (error) {
      console.error('Generation error:', error)
      setErrors([error.message])
      toast.error('Failed to generate JOLT spec: ' + error.message)
    } finally {
      setGenerating(false)
    }
  }

  const handleValidate = async () => {
    try {
      setValidating(true)
      setValidationErrors([])

      const parsedSpec = parseJson(joltSpec)
      const parsedSource = parseJson(sourceJson)
      const result = await validateJolt(parsedSpec, parsedSource)

      setIsValid(result.valid)
      setValidationErrors(result.errors || [])

      if (result.valid) {
        if (result.output) {
          setTransformedOutput(result.output)
        }
        toast.success('JOLT spec is valid!')
      } else {
        toast.error(`Validation failed: ${result.errors.length} error(s)`)
      }
    } catch (error) {
      console.error('Validation error:', error)
      setIsValid(false)
      setValidationErrors([error.message])
      toast.error('Validation failed: ' + error.message)
    } finally {
      setValidating(false)
    }
  }

  const handleAnalyze = async () => {
    try {
      setAnalyzing(true)
      const parsedSpec = parseJson(joltSpec)
      const parsedSource = parseJson(sourceJson)
      const result = await analyzeJolt(parsedSpec, parsedSource)
      setAnalysis(result)
      toast.success('Analysis complete!')
    } catch (error) {
      console.error('Analysis error:', error)
      toast.error('Analysis failed: ' + error.message)
    } finally {
      setAnalyzing(false)
    }
  }

  const handlePreview = async () => {
    try {
      setPreviewing(true)
      setErrors([])

      const parsedSpec = parseJson(joltSpec)
      const parsedSource = parseJson(sourceJson)
      const result = await previewTransformation(parsedSource, parsedSpec)

      if (result.success) {
        setTransformedOutput(result.output)
        toast.success('Transformation preview complete!')
      } else {
        setErrors(result.errors)
        toast.error('Transformation failed')
      }
    } catch (error) {
      console.error('Preview error:', error)
      setErrors([error.message])
      toast.error('Preview failed: ' + error.message)
    } finally {
      setPreviewing(false)
    }
  }

  const handleTemplateSelect = (template) => {
    setSourceJson(template)
    setShowTemplateSelector(false)
  }

  const handleClear = () => {
    setSourceJson('{}')
    setInstruction('')
    setJoltSpec('[]')
    setTransformedOutput(null)
    setExplanation('')
    setAnalysis(null)
    setErrors([])
    setIsValid(null)
    setValidationErrors([])
    toast.info('Workspace cleared')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-background to-muted">
      {/* Header */}
      <header className="border-b bg-card/50 backdrop-blur">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2">
                <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
                  <FileJson className="h-6 w-6 text-primary" />
                </div>
                <div>
                  <h1 className="text-2xl font-bold">JSONGenie</h1>
                  <p className="text-xs text-muted-foreground">
                    AI-Powered JSON Transformations
                  </p>
                </div>
              </div>
              <div className="ml-4">
                {backendStatus === 'online' ? (
                  <div className="flex items-center gap-2 text-xs text-green-600 dark:text-green-400">
                    <CheckCircle2 className="h-4 w-4" />
                    Backend Online
                  </div>
                ) : backendStatus === 'offline' ? (
                  <div className="flex items-center gap-2 text-xs text-destructive">
                    <XCircle className="h-4 w-4" />
                    Backend Offline
                  </div>
                ) : null}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => window.open('http://localhost:8000/docs', '_blank')}
              >
                <Book className="h-4 w-4 mr-2" />
                API Docs
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => window.open('https://github.com/jsongenie/jsongenie', '_blank')}
              >
                <Github className="h-4 w-4 mr-2" />
                GitHub
              </Button>
              <Button variant="outline" size="sm" onClick={handleClear}>
                Clear All
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-6">
        {backendStatus === 'offline' && (
          <Alert variant="destructive" className="mb-4">
            <AlertDescription>
              <strong>Backend is offline!</strong> Please start the backend server at{' '}
              <code>http://localhost:8000</code>
              <div className="mt-2">
                <code className="text-xs bg-background/50 px-2 py-1 rounded">
                  cd backend && uvicorn app.main:app --reload
                </code>
              </div>
            </AlertDescription>
          </Alert>
        )}

        <div className="grid gap-6">
          {/* Top Row */}
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="space-y-4">
              <JsonEditor
                title="Source JSON"
                value={sourceJson}
                onChange={setSourceJson}
                height="300px"
              />

              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowTemplateSelector(!showTemplateSelector)}
                  className="flex-1"
                >
                  <FileJson className="h-4 w-4 mr-2" />
                  Load Template
                </Button>
              </div>

              {showTemplateSelector && (
                <TemplateSelector
                  onSelect={handleTemplateSelect}
                  onClose={() => setShowTemplateSelector(false)}
                />
              )}
            </div>

            <div className="space-y-4">
              <InstructionInput
                value={instruction}
                onChange={setInstruction}
                onGenerate={handleGenerate}
                loading={generating}
                disabled={backendStatus === 'offline'}
                samples={sampleInstructions}
              />

              {explanation && (
                <Alert variant="info">
                  <AlertDescription>
                    <strong className="block mb-1">AI Explanation:</strong>
                    {explanation}
                  </AlertDescription>
                </Alert>
              )}
            </div>
          </div>

          {/* Middle Row */}
          <div className="space-y-4">
            <JoltViewer
              value={joltSpec}
              onChange={setJoltSpec}
              isValid={isValid}
              validationErrors={validationErrors}
              onValidate={handleValidate}
              height="350px"
            />

            <div className="flex gap-2 flex-wrap">
              <Button
                onClick={handlePreview}
                disabled={previewing || backendStatus === 'offline'}
                variant="default"
              >
                <Play className="h-4 w-4 mr-2" />
                {previewing ? 'Previewing...' : 'Preview Transformation'}
              </Button>

              <Button
                onClick={handleValidate}
                disabled={validating || backendStatus === 'offline'}
                variant="outline"
              >
                <CheckCircle2 className="h-4 w-4 mr-2" />
                {validating ? 'Validating...' : 'Validate Spec'}
              </Button>

              <Button
                onClick={handleAnalyze}
                disabled={analyzing || backendStatus === 'offline'}
                variant="outline"
              >
                <Search className="h-4 w-4 mr-2" />
                {analyzing ? 'Analyzing...' : 'Analyze Rules'}
              </Button>
            </div>
          </div>

          {/* Bottom Row */}
          <div>
            <ResultPanel
              transformedOutput={transformedOutput}
              explanation={explanation}
              analysis={analysis}
              errors={errors}
              height="400px"
            />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t mt-12 py-6 bg-card/30 backdrop-blur">
        <div className="container mx-auto px-4">
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <div>
              <p>JSONGenie v1.0.0 - AI-Powered JSON Transformations</p>
              <p className="text-xs mt-1">
                Built with React, FastAPI, and Google Gemini
              </p>
            </div>
            <div className="flex items-center gap-4">
              <a
                href="https://github.com/jsongenie/jsongenie"
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-foreground transition-colors"
              >
                Documentation
              </a>
              <a
                href="http://localhost:8000/docs"
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-foreground transition-colors"
              >
                API Reference
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  )
}

export default EditorPage