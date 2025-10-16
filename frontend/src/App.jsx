import React from 'react'
import EditorPage from '@/pages/EditorPage'
import { Toaster } from 'sonner'

function App() {
  return (
    <div className="min-h-screen bg-background">
      <Toaster position="top-right" richColors />
      <EditorPage />
    </div>
  )
}

export default App