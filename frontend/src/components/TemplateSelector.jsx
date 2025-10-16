import React from 'react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { FileJson, X } from 'lucide-react'
import { sampleJsonTemplates } from '@/lib/utils'
import { toast } from 'sonner'

const TemplateSelector = ({ onSelect, onClose }) => {
  const templates = Object.entries(sampleJsonTemplates)

  const handleSelect = (template) => {
    onSelect(JSON.stringify(template.data, null, 2))
    toast.success(`Loaded template: ${template.name}`)
    if (onClose) onClose()
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <FileJson className="h-5 w-5 text-primary" />
            Sample JSON Templates
          </CardTitle>
          {onClose && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onClose}
            >
              <X className="h-4 w-4" />
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {templates.map(([key, template]) => (
          <Card
            key={key}
            className="cursor-pointer hover:bg-accent transition-colors"
            onClick={() => handleSelect(template)}
          >
            <CardContent className="p-4">
              <div className="flex items-start justify-between">
                <div>
                  <h4 className="font-semibold text-sm mb-1">{template.name}</h4>
                  <pre className="text-xs text-muted-foreground bg-muted p-2 rounded overflow-x-auto">
                    {JSON.stringify(template.data, null, 2).substring(0, 150)}...
                  </pre>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </CardContent>
    </Card>
  )
}

export default TemplateSelector