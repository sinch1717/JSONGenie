import React from 'react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Textarea } from '@/components/ui/Textarea'
import { Sparkles, Loader2, RotateCcw } from 'lucide-react'
import { Badge } from '@/components/ui/Badge'

const InstructionInput = ({
  value,
  onChange,
  onGenerate,
  loading = false,
  disabled = false,
  samples = [],
}) => {
  const handleSampleClick = (sample) => {
    onChange(sample)
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-primary" />
            Natural Language Instruction
          </CardTitle>
          {loading && (
            <Badge variant="secondary">
              <Loader2 className="h-3 w-3 mr-1 animate-spin" />
              Generating...
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <Textarea
          placeholder="Describe your transformation in plain English... e.g., 'Move user.name to customer.fullName and remove password field'"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled || loading}
          rows={3}
          className="resize-none"
        />
        
        <div className="flex items-center justify-between gap-2">
          <Button
            onClick={onGenerate}
            disabled={disabled || loading || !value.trim()}
            className="flex-1"
            size="lg"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Generating JOLT Spec...
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4 mr-2" />
                Generate JOLT Spec
              </>
            )}
          </Button>
          
          {value && (
            <Button
              variant="outline"
              size="lg"
              onClick={() => onChange('')}
              disabled={loading}
              title="Clear instruction"
            >
              <RotateCcw className="h-4 w-4" />
            </Button>
          )}
        </div>

        {samples.length > 0 && (
          <div className="space-y-2">
            <p className="text-sm text-muted-foreground">Or try a sample:</p>
            <div className="flex flex-wrap gap-2">
              {samples.slice(0, 4).map((sample, index) => (
                <Button
                  key={index}
                  variant="outline"
                  size="sm"
                  onClick={() => handleSampleClick(sample)}
                  disabled={loading}
                  className="text-xs"
                >
                  {sample.substring(0, 40)}...
                </Button>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default InstructionInput