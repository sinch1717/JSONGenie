import React, { useRef, useEffect } from 'react'
import Editor from '@monaco-editor/react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Upload, Download, Copy, FileJson, Check } from 'lucide-react'
import { toast } from 'sonner'
import { copyToClipboard, downloadFile, formatJson } from '@/lib/utils'

const JsonEditor = ({
  title,
  value,
  onChange,
  readOnly = false,
  placeholder = '{}',
  height = '400px',
  showActions = true,
}) => {
  const editorRef = useRef(null)
  const [copied, setCopied] = React.useState(false)

  const handleEditorDidMount = (editor, monaco) => {
    editorRef.current = editor

    // Configure JSON validation
    monaco.languages.json.jsonDefaults.setDiagnosticsOptions({
      validate: true,
      schemas: [],
    })
  }

  const handleFormat = () => {
    try {
      const formatted = formatJson(value)
      onChange(formatted)
      toast.success('JSON formatted successfully')
    } catch (error) {
      toast.error('Invalid JSON: ' + error.message)
    }
  }

  const handleCopy = async () => {
    const success = await copyToClipboard(value)
    if (success) {
      setCopied(true)
      toast.success('Copied to clipboard')
      setTimeout(() => setCopied(false), 2000)
    } else {
      toast.error('Failed to copy')
    }
  }

  const handleDownload = () => {
    try {
      const timestamp = new Date().toISOString().replace(/[:.]/g, '-')
      const filename = `${title.toLowerCase().replace(/\s/g, '-')}-${timestamp}.json`
      downloadFile(value, filename)
      toast.success('Downloaded successfully')
    } catch (error) {
      toast.error('Failed to download')
    }
  }

  const handleUpload = () => {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = '.json'
    input.onchange = (e) => {
      const file = e.target.files[0]
      if (file) {
        const reader = new FileReader()
        reader.onload = (event) => {
          try {
            const content = event.target.result
            // Validate JSON
            JSON.parse(content)
            onChange(content)
            toast.success('File uploaded successfully')
          } catch (error) {
            toast.error('Invalid JSON file')
          }
        }
        reader.readAsText(file)
      }
    }
    input.click()
  }

  return (
    <Card className="h-full flex flex-col">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileJson className="h-5 w-5 text-primary" />
            <CardTitle className="text-lg">{title}</CardTitle>
          </div>
          {showActions && (
            <div className="flex items-center gap-2">
              {!readOnly && (
                <>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={handleUpload}
                    title="Upload JSON file"
                  >
                    <Upload className="h-4 w-4" />
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={handleFormat}
                    title="Format JSON"
                  >
                    Format
                  </Button>
                </>
              )}
              <Button
                size="sm"
                variant="outline"
                onClick={handleCopy}
                title="Copy to clipboard"
              >
                {copied ? (
                  <Check className="h-4 w-4 text-green-500" />
                ) : (
                  <Copy className="h-4 w-4" />
                )}
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={handleDownload}
                title="Download JSON"
              >
                <Download className="h-4 w-4" />
              </Button>
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent className="flex-1 p-0">
        <div className="h-full border-t">
          <Editor
            height={height}
            defaultLanguage="json"
            value={value}
            onChange={onChange}
            onMount={handleEditorDidMount}
            theme="vs-dark"
            options={{
              readOnly,
              minimap: { enabled: false },
              fontSize: 14,
              lineNumbers: 'on',
              scrollBeyondLastLine: false,
              automaticLayout: true,
              tabSize: 2,
              wordWrap: 'on',
              formatOnPaste: true,
              formatOnType: true,
            }}
          />
        </div>
      </CardContent>
    </Card>
  )
}

export default JsonEditor