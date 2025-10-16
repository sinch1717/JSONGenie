import React from 'react'
import Editor from '@monaco-editor/react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Download, Copy, Check, Wand2 } from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import { toast } from 'sonner'
import { copyToClipboard, downloadFile } from '@/lib/utils'

const JoltViewer = ({
  value,
  onChange,
  readOnly = false,
  isValid = null,
  validationErrors = [],
  onValidate,
  onOptimize,
  height = '400px',
}) => {
  const [copied, setCopied] = React.useState(false)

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
      const filename = `jolt-spec-${timestamp}.json`
      downloadFile(value, filename)
      toast.success('Downloaded successfully')
    } catch (error) {
      toast.error('Failed to download')
    }
  }

  const getValidationBadge = () => {
    if (isValid === null) return null
    
    if (isValid) {
      return (
        <Badge variant="success" className="ml-2">
          ✓ Valid
        </Badge>
      )
    } else {
      return (
        <Badge variant="destructive" className="ml-2">
          ✗ Invalid
        </Badge>
      )
    }
  }

  return (
    <Card className="h-full flex flex-col">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center">
            <Wand2 className="h-5 w-5 text-primary mr-2" />
            <CardTitle className="text-lg">JOLT Specification</CardTitle>
            {getValidationBadge()}
          </div>
          <div className="flex items-center gap-2">
            {onValidate && (
              <Button
                size="sm"
                variant="outline"
                onClick={onValidate}
                title="Validate specification"
              >
                Validate
              </Button>
            )}
            {onOptimize && (
              <Button
                size="sm"
                variant="outline"
                onClick={onOptimize}
                title="Optimize specification"
              >
                Optimize
              </Button>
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
              title="Download JOLT spec"
            >
              <Download className="h-4 w-4" />
            </Button>
          </div>
        </div>
        {validationErrors.length > 0 && (
          <div className="mt-2 space-y-1">
            {validationErrors.map((error, index) => (
              <div
                key={index}
                className="text-sm text-destructive bg-destructive/10 px-2 py-1 rounded"
              >
                {error}
              </div>
            ))}
          </div>
        )}
      </CardHeader>
      <CardContent className="flex-1 p-0">
        <div className="h-full border-t">
          <Editor
            height={height}
            defaultLanguage="json"
            value={value}
            onChange={onChange}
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

export default JoltViewer