import React from 'react';
import { useState, useEffect } from 'react';
import AgentMonitor from './AgentMonitor';
import FileManager from './FileManager';
import JSONViewer from './JSONViewer';
import JOLTViewer from './JOLTViewer';
import NotificationCenter from './NotificationCenter';
import { useWebSocket } from '.src/hooks/useWebSocket';

function Dashboard() {
  const { isConnected, lastMessage, subscribe } = useWebSocket('ws://localhost:8000/ws');
  const [notifications, setNotifications] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [currentJolt, setCurrentJolt] = useState(null);

  useEffect(() => {
    // Subscribe to agent events for notifications
    const unsubscribers = [];

    unsubscribers.push(subscribe('agent:auto_updated', (data) => {
      addNotification({
        type: 'success',
        title: 'JOLT Auto-Updated',
        message: `${data.use_case} v${data.version} updated successfully`,
        action: () => loadJolt(data.jolt_path)
      });
    }));

    unsubscribers.push(subscribe('agent:manual_review_required', (data) => {
      addNotification({
        type: 'warning',
        title: 'Manual Review Required',
        message: `${data.use_case}: ${data.reason}`,
        action: () => console.log('Open review panel')
      });
    }));

    unsubscribers.push(subscribe('agent:error', (data) => {
      addNotification({
        type: 'error',
        title: 'Agent Error',
        message: data.error
      });
    }));

    unsubscribers.push(subscribe('agent:jolt_generated', (data) => {
      addNotification({
        type: 'info',
        title: 'JOLT Generated',
        message: `New JOLT spec available for ${data.use_case}`,
        action: () => loadJolt(data.jolt_path)
      });
      
      // Auto-load the new JOLT
      loadJolt(data.jolt_path);
    }));

    return () => {
      unsubscribers.forEach(unsub => unsub && unsub());
    };
  }, [subscribe]);

  const addNotification = (notification) => {
    setNotifications(prev => [
      { id: Date.now(), ...notification, timestamp: new Date() },
      ...prev
    ].slice(0, 10)); // Keep last 10
  };

  const loadJolt = async (joltPath) => {
    try {
      // Fetch JOLT spec from backend
      const response = await fetch(`http://localhost:8000/api/files/${joltPath}`);
      const jolt = await response.json();
      setCurrentJolt(jolt);
    } catch (error) {
      console.error('Error loading JOLT:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 shadow-sm">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-xl">J</span>
              </div>
              <div>
                <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
                  JSONGenie v2.0
                </h1>
                <p className="text-xs text-slate-600">Agentic JSON Transformation</p>
              </div>
            </div>

            {/* Connection Status */}
            <div className="flex items-center gap-3">
              <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg ${
                isConnected ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'
              }`}>
                <div className={`w-2 h-2 rounded-full ${
                  isConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'
                }`} />
                <span className="text-sm font-medium">
                  {isConnected ? 'Live' : 'Offline'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {/* Notification Center */}
        <NotificationCenter notifications={notifications} />

        {/* Grid Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
          {/* Left Column - Agent Monitor */}
          <div className="lg:col-span-1">
            <AgentMonitor />
          </div>

          {/* Middle Column - File Manager */}
          <div className="lg:col-span-2">
            <FileManager onFileSelect={setSelectedFile} />
          </div>
        </div>

        {/* Bottom Section - JSON & JOLT Viewers */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
          {/* JSON Viewer */}
          <JSONViewer file={selectedFile} />

          {/* JOLT Viewer */}
          <JOLTViewer jolt={currentJolt} />
        </div>

        {/* Info Panel */}
        <div className="mt-6 p-6 bg-white rounded-xl shadow-lg border border-slate-200">
          <h3 className="text-lg font-bold text-slate-800 mb-3">🤖 How It Works</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 bg-blue-50 rounded-lg">
              <div className="text-2xl mb-2">📂</div>
              <h4 className="font-semibold text-slate-800 mb-1">1. Upload Files</h4>
              <p className="text-sm text-slate-600">
                Upload input and target JSON files to the workspace
              </p>
            </div>
            <div className="p-4 bg-green-50 rounded-lg">
              <div className="text-2xl mb-2">🔍</div>
              <h4 className="font-semibold text-slate-800 mb-1">2. Agent Monitors</h4>
              <p className="text-sm text-slate-600">
                File watcher detects changes and triggers analysis
              </p>
            </div>
            <div className="p-4 bg-purple-50 rounded-lg">
              <div className="text-2xl mb-2">⚡</div>
              <h4 className="font-semibold text-slate-800 mb-1">3. Auto-Generate</h4>
              <p className="text-sm text-slate-600">
                JOLT specs generated automatically with high confidence
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default Dashboard;