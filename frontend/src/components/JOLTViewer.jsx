import React from 'react'
import { useState } from 'react'
import { Copy, Check, Maximize2, Minimize2, Download, Info } from 'lucide-react'

const JOLTViewer = ({ spec }) => {
  const [copied, setCopied] = useState(false)
  const [expanded, setExpanded] = useState(true)
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [showInfo, setShowInfo] = useState(false)

  const handleCopy = () => {
    if (spec) {
      navigator.clipboard.writeText(JSON.stringify(spec, null, 2))
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  const handleDownload = () => {
    if (spec) {
      const blob = new Blob([JSON.stringify(spec, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `jolt-spec-${Date.now()}.json`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
    }
  }

  // Syntax highlighting for JOLT operations
  const highlightJolt = (joltSpec) => {
    const str = JSON.stringify(joltSpec, null, 2)
    
    return str
      .replace(/"(shift|default|cardinality|sort|modify-default-beta|modify-overwrite-beta|modify-define-beta|remove)":/g, 
        '<span class="text-purple-400">"$1":</span>')
      .replace(/"([^"]+)":/g, '<span class="text-blue-400">"$1":</span>')
      .replace(/: "([^"]+)"/g, ': <span class="text-green-400">"$1"</span>')
      .replace(/: (\d+)/g, ': <span class="text-yellow-400">$1</span>')
      .replace(/: (true|false|null)/g, ': <span class="text-orange-400">$1</span>')
  }

  if (!spec) {
    return (
      <div className="bg-gray-900 rounded-lg p-8 border border-gray-700">
        <div className="text-center text-gray-500">
          <p className="text-lg">No JOLT specification generated</p>
          <p className="text-sm mt-2">Click "Generate JOLT" to create a transformation spec</p>
        </div>
      </div>
    )
  }

  return (
    <div className={`${isFullscreen ? 'fixed inset-0 z-50 bg-gray-900 p-6' : 'relative'}`}>
      <div className="bg-gray-900 rounded-lg border border-gray-700 overflow-hidden h-full flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setExpanded(!expanded)}
              className="text-gray-400 hover:text-white transition-colors text-sm"
            >
              {expanded ? '▼' : '▶'} JOLT
            </button>
            <span className="text-xs text-gray-500">
              {Array.isArray(spec) ? spec.length : Object.keys(spec).length} operations
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowInfo(!showInfo)}
              className="p-1.5 hover:bg-gray-700 rounded transition-colors"
              title="JOLT Info"
            >
              <Info className="w-4 h-4 text-gray-400" />
            </button>
            <button
              onClick={handleDownload}
              className="p-1.5 hover:bg-gray-700 rounded transition-colors"
              title="Download JOLT"
            >
              <Download className="w-4 h-4 text-gray-400" />
            </button>
            <button
              onClick={handleCopy}
              className="p-1.5 hover:bg-gray-700 rounded transition-colors"
              title="Copy JOLT"
            >
              {copied ? (
                <Check className="w-4 h-4 text-green-500" />
              ) : (
                <Copy className="w-4 h-4 text-gray-400" />
              )}
            </button>
            <button
              onClick={() => setIsFullscreen(!isFullscreen)}
              className="p-1.5 hover:bg-gray-700 rounded transition-colors"
              title={isFullscreen ? 'Exit fullscreen' : 'Fullscreen'}
            >
              {isFullscreen ? (
                <Minimize2 className="w-4 h-4 text-gray-400" />
              ) : (
                <Maximize2 className="w-4 h-4 text-gray-400" />
              )}
            </button>
          </div>
        </div>

        {/* Info Panel */}
        {showInfo && expanded && (
          <div className="px-4 py-3 bg-blue-900/20 border-b border-blue-800/30 text-sm text-blue-300">
            <p className="font-semibold mb-1">JOLT Specification</p>
            <p className="text-xs text-blue-400">
              This is a JSON transformation specification using the JOLT library. 
              It defines how to transform the input JSON into the target structure.
            </p>
          </div>
        )}

        {/* Content */}
        {expanded && (
          <div className={`overflow-auto p-4 ${isFullscreen ? 'flex-1' : 'max-h-96'}`}>
            <pre 
              className="text-sm font-mono"
              dangerouslySetInnerHTML={{ __html: highlightJolt(spec) }}
            />
          </div>
        )}
      </div>
    </div>
  )
}

export default JOLTViewer