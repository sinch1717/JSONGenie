import React from 'react'
import Editor from '@monaco-editor/react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs'
import { Download, Copy, Check, Eye, MessageSquare } from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import { Alert, AlertDescription } from '@/components/ui/Alert'
import { toast } from 'sonner'
import { copyToClipboard, downloadFile, formatJson } from '@/lib/utils'

const ResultPanel = ({
  transformedOutput = null,
  explanation = '',
  analysis = null,
  errors = [],
  height = '400px',
}) => {
  const [activeTab, setActiveTab] = React.useState('output')
  const [copied, setCopied] = React.useState(false)

  const hasOutput = transformedOutput !== null
  const hasExplanation = explanation && explanation.length > 0
  const hasAnalysis = analysis && analysis.analysis && analysis.analysis.length > 0
  const hasErrors = errors.length > 0

  const handleCopy = async (content) => {
    const success = await copyToClipboard(content)
    if (success) {
      setCopied(true)
      toast.success('Copied to clipboard')
      setTimeout(() => setCopied(false), 2000)
    } else {
      toast.error('Failed to copy')
    }
  }

  const handleDownload = (content, filename) => {
    try {
      downloadFile(content, filename)
      toast.success('Downloaded successfully')
    } catch (error) {
      toast.error('Failed to download')
    }
  }

  React.useEffect(() => {
    // Auto-switch to errors tab if there are errors
    if (hasErrors && !hasOutput) {
      setActiveTab('errors')
    } else if (hasOutput) {
      setActiveTab('output')
    }
  }, [hasErrors, hasOutput])

  return (
    <Card className="h-full flex flex-col">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <Eye className="h-5 w-5 text-primary" />
            Results
            {hasErrors && (
              <Badge variant="destructive">{errors.length} error{errors.length > 1 ? 's' : ''}</Badge>
            )}
          </CardTitle>
        </div>
      </CardHeader>
      <CardContent className="flex-1 p-0">
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="w-full justify-start rounded-none border-b bg-transparent p-0">
            <TabsTrigger
              tabValue="output"
              className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary"
            >
              Transformed Output
            </TabsTrigger>
            <TabsTrigger
              tabValue="explanation"
              className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary"
            >
              Explanation
            </TabsTrigger>
            {hasAnalysis && (
              <TabsTrigger
                tabValue="analysis"
                className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary"
              >
                Detailed Analysis
              </TabsTrigger>
            )}
            {hasErrors && (
              <TabsTrigger
                tabValue="errors"
                className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary text-destructive"
              >
                Errors
              </TabsTrigger>
            )}
          </TabsList>

          <TabsContent tabValue="output" className="mt-0">
            {hasOutput ? (
              <div className="relative">
                <div className="absolute right-2 top-2 z-10 flex gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => handleCopy(formatJson(transformedOutput))}
                  >
                    {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => handleDownload(
                      formatJson(transformedOutput),
                      `transformed-${Date.now()}.json`
                    )}
                  >
                    <Download className="h-4 w-4" />
                  </Button>
                </div>
                <Editor
                  height={height}
                  defaultLanguage="json"
                  value={formatJson(transformedOutput)}
                  theme="vs-dark"
                  options={{
                    readOnly: true,
                    minimap: { enabled: false },
                    fontSize: 14,
                    lineNumbers: 'on',
                    scrollBeyondLastLine: false,
                    automaticLayout: true,
                    tabSize: 2,
                    wordWrap: 'on',
                  }}
                />
              </div>
            ) : (
              <div className="flex items-center justify-center h-full text-muted-foreground p-8">
                <div className="text-center">
                  <Eye className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>No output yet. Generate a transformation to see results here.</p>
                </div>
              </div>
            )}
          </TabsContent>

          <TabsContent tabValue="explanation" className="mt-0 p-4">
            {hasExplanation ? (
              <div className="space-y-4">
                <Alert variant="info">
                  <MessageSquare className="h-4 w-4" />
                  <AlertDescription>
                    <div className="prose prose-sm max-w-none dark:prose-invert">
                      <p className="whitespace-pre-wrap">{explanation}</p>
                    </div>
                  </AlertDescription>
                </Alert>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => handleCopy(explanation)}
                  className="w-full"
                >
                  <Copy className="h-4 w-4 mr-2" />
                  Copy Explanation
                </Button>
              </div>
            ) : (
              <div className="flex items-center justify-center h-full text-muted-foreground">
                <div className="text-center">
                  <MessageSquare className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>No explanation available yet.</p>
                </div>
              </div>
            )}
          </TabsContent>

          {hasAnalysis && (
            <TabsContent tabValue="analysis" className="mt-0 p-4">
              <div className="space-y-4">
                {analysis.overall_summary && (
                  <Alert variant="info">
                    <AlertDescription>
                      <strong className="block mb-2">Overall Summary:</strong>
                      {analysis.overall_summary}
                    </AlertDescription>
                  </Alert>
                )}
                <div className="space-y-3">
                  {analysis.analysis.map((item, index) => (
                    <Card key={index}>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-sm flex items-center justify-between">
                          <span>Rule {item.rule_index + 1}: {item.operation}</span>
                          <Badge variant="outline">{item.operation}</Badge>
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        <p className="text-sm text-muted-foreground">{item.explanation}</p>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </div>
            </TabsContent>
          )}

          {hasErrors && (
            <TabsContent tabValue="errors" className="mt-0 p-4">
              <div className="space-y-2">
                {errors.map((error, index) => (
                  <Alert key={index} variant="destructive">
                    <AlertDescription>
                      <strong>Error {index + 1}:</strong> {error}
                    </AlertDescription>
                  </Alert>
                ))}
              </div>
            </TabsContent>
          )}
        </Tabs>
      </CardContent>
    </Card>
  )
}

export default ResultPanel