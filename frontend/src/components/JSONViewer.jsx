import React from 'react'
import { useState } from 'react'
import { Copy, Check, Maximize2, Minimize2 } from 'lucide-react'

const JSONViewer = ({ data }) => {
  const [copied, setCopied] = useState(false)
  const [expanded, setExpanded] = useState(true)
  const [isFullscreen, setIsFullscreen] = useState(false)

  const handleCopy = () => {
    if (data) {
      navigator.clipboard.writeText(JSON.stringify(data, null, 2))
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  if (!data) {
    return (
      <div className="bg-gray-900 rounded-lg p-8 border border-gray-700">
        <div className="text-center text-gray-500">
          <p className="text-lg">No data to display</p>
          <p className="text-sm mt-2">Upload a JSON file to get started</p>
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
              {expanded ? '▼' : '▶'} JSON
            </button>
            <span className="text-xs text-gray-500">
              {Object.keys(data).length} keys
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleCopy}
              className="p-1.5 hover:bg-gray-700 rounded transition-colors"
              title="Copy JSON"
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

        {/* Content */}
        {expanded && (
          <div className={`overflow-auto p-4 ${isFullscreen ? 'flex-1' : 'max-h-96'}`}>
            <pre className="text-sm text-gray-300 font-mono">
              {JSON.stringify(data, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  )
}

export default JSONViewer;