import React from 'react';

import { useState, useEffect } from 'react';
import { Sparkles, Zap, Settings, Info } from 'lucide-react';
import AgentMonitor from './components/AgentMonitor';
import FileManager from './components/FileManager';
import JSONViewer from './components/JSONViewer';
import JOLTViewer from './components/JOLTViewer';
import NotificationCenter from './components/NotificationCenter';
import { useWebSocket } from './hooks/useWebsocket';
import api from './services/api';

function App() {
  // WebSocket connection
  const { isConnected, subscribe } = useWebSocket(
    import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws'
  );

  // State management
  const [notifications, setNotifications] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [currentJolt, setCurrentJolt] = useState(null);
  const [systemHealth, setSystemHealth] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [activeView, setActiveView] = useState('dashboard'); // dashboard | history | settings
  const [darkMode, setDarkMode] = useState(false);

  // Load system health on mount
  useEffect(() => {
    loadSystemHealth();
    const interval = setInterval(loadSystemHealth, 30000); // Check every 30s
    return () => clearInterval(interval);
  }, []);

  // Subscribe to WebSocket events
  useEffect(() => {
    if (!isConnected) return;

    const unsubscribers = [];

    // Auto-update notifications
    unsubscribers.push(
      subscribe('agent:auto_updated', (data) => {
        addNotification({
          type: 'success',
          title: '✅ JOLT Auto-Updated',
          message: `${data.use_case} v${data.version} has been automatically updated`,
          duration: 5000,
          action: {
            label: 'View JOLT',
            onClick: () => loadJoltSpec(data.jolt_path)
          }
        });
        
        // Auto-load the new JOLT
        loadJoltSpec(data.jolt_path);
      })
    );

    // Manual review required
    unsubscribers.push(
      subscribe('agent:manual_review_required', (data) => {
        addNotification({
          type: 'warning',
          title: '⚠️ Manual Review Required',
          message: `${data.use_case}: ${data.reason}`,
          duration: 10000,
          action: {
            label: 'Review Changes',
            onClick: () => handleReviewRequest(data)
          }
        });
      })
    );

    // JOLT suggested (needs approval)
    unsubscribers.push(
      subscribe('agent:jolt_suggested', (data) => {
        addNotification({
          type: 'info',
          title: '💡 JOLT Suggestion',
          message: `Review suggested JOLT for ${data.use_case} v${data.version}`,
          duration: 15000,
          action: {
            label: 'Review & Approve',
            onClick: () => handleJoltSuggestion(data)
          }
        });
        
        // Show suggested JOLT
        setCurrentJolt({
          spec: data.suggested_jolt,
          status: 'suggested',
          analysis: data.analysis
        });
      })
    );

    // Error notifications
    unsubscribers.push(
      subscribe('agent:error', (data) => {
        addNotification({
          type: 'error',
          title: '❌ Agent Error',
          message: data.error || 'An unknown error occurred',
          duration: 8000
        });
      })
    );

    // Validation failed
    unsubscribers.push(
      subscribe('agent:validation_failed', (data) => {
        addNotification({
          type: 'error',
          title: '❌ Validation Failed',
          message: `JOLT validation failed for ${data.use_case}`,
          duration: 10000,
          details: data.errors
        });
      })
    );

    // File detected
    unsubscribers.push(
      subscribe('agent:file_detected', (data) => {
        addNotification({
          type: 'info',
          title: '📄 File Detected',
          message: `Agent detected: ${data.file}`,
          duration: 3000
        });
      })
    );

    // Analysis complete
    unsubscribers.push(
      subscribe('agent:analysis_complete', (data) => {
        addNotification({
          type: 'info',
          title: '🔬 Analysis Complete',
          message: `${data.use_case}: ${data.changes.length} changes detected (confidence: ${(data.confidence * 100).toFixed(0)}%)`,
          duration: 5000
        });
      })
    );

    // JOLT generated
    unsubscribers.push(
      subscribe('agent:jolt_generated', (data) => {
        addNotification({
          type: 'success',
          title: '🎉 JOLT Generated',
          message: `New JOLT spec for ${data.use_case} v${data.version}`,
          duration: 5000,
          action: {
            label: 'View',
            onClick: () => loadJoltSpec(data.jolt_path)
          }
        });
      })
    );

    // Connection established
    unsubscribers.push(
      subscribe('connection:established', (data) => {
        addNotification({
          type: 'success',
          title: '🔗 Connected',
          message: 'WebSocket connection established',
          duration: 3000
        });
      })
    );

    return () => {
      unsubscribers.forEach(unsub => unsub && unsub());
    };
  }, [isConnected, subscribe]);

  // Load system health
  const loadSystemHealth = async () => {
    try {
      const health = await api.getStatus();
      setSystemHealth(health);
    } catch (error) {
      console.error('Error loading health:', error);
    }
  };

  // Add notification
  const addNotification = (notification) => {
    const id = Date.now() + Math.random();
    setNotifications(prev => [
      { 
        id, 
        timestamp: new Date(),
        ...notification 
      },
      ...prev
    ].slice(0, 20)); // Keep last 20 notifications

    // Auto-remove after duration
    if (notification.duration) {
      setTimeout(() => {
        removeNotification(id);
      }, notification.duration);
    }
  };

  // Remove notification
  const removeNotification = (id) => {
    setNotifications(prev => prev.filter(n => n.id !== id));
  };

  // Load JOLT specification
  const loadJoltSpec = async (joltPath) => {
    try {
      const jolt = await api.getFileContent(joltPath);
      setCurrentJolt({
        spec: jolt,
        path: joltPath,
        status: 'active'
      });
    } catch (error) {
      console.error('Error loading JOLT:', error);
      addNotification({
        type: 'error',
        title: 'Error',
        message: `Failed to load JOLT: ${error.message}`,
        duration: 5000
      });
    }
  };

  // Handle file selection from FileManager
  const handleFileSelect = async (file) => {
    try {
      const content = await api.getFileContent(file.path);
      setSelectedFile({
        ...file,
        content: content
      });
    } catch (error) {
      console.error('Error loading file:', error);
      addNotification({
        type: 'error',
        title: 'Error',
        message: `Failed to load file: ${error.message}`,
        duration: 5000
      });
    }
  };

  // Handle review request
  const handleReviewRequest = (data) => {
    // In a real implementation, this would open a review modal
    console.log('Review request:', data);
    setActiveView('review');
  };

  // Handle JOLT suggestion
  const handleJoltSuggestion = (data) => {
    // In a real implementation, this would open approval modal
    console.log('JOLT suggestion:', data);
  };

  // Clear all notifications
  const clearAllNotifications = () => {
    setNotifications([]);
  };

  return (
  <div className={`min-h-screen transition-colors duration-500 ${darkMode ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-700 text-white' : 'bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50 text-slate-900'}`}>
      {/* Header */}
      <header className="bg-white border-b border-slate-200 shadow-sm sticky top-0 z-50">
  <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            {/* Logo & Title */}
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 ${darkMode ? 'bg-gradient-to-br from-purple-700 to-indigo-900' : 'bg-gradient-to-br from-blue-600 to-indigo-600'} rounded-xl flex items-center justify-center shadow-lg animate-spin-slow`}>
                <Sparkles className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className={`text-2xl font-bold ${darkMode ? 'bg-gradient-to-r from-purple-400 to-indigo-400' : 'bg-gradient-to-r from-blue-600 to-indigo-600'} bg-clip-text text-transparent`}>
                  JSONGenie v2.0
                </h1>
                <p className={`text-xs ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>Agentic JSON Transformation Platform</p>
              </div>
            </div>

            {/* Center - Navigation */}
            <nav className="hidden md:flex items-center gap-2">
              <button
                onClick={() => setActiveView('dashboard')}
                className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors ${
                  activeView === 'dashboard'
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                Dashboard
              </button>
              <button
                onClick={() => setActiveView('transformations')}
                className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors ${
                  activeView === 'transformations'
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                Transformations
              </button>
              <button
                onClick={() => setActiveView('history')}
                className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors ${
                  activeView === 'history'
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                History
              </button>
            </nav>

            {/* Right - Status & Actions */}
            <div className="flex items-center gap-3">
              {/* System Health */}
              {systemHealth && (
                <div className="hidden lg:flex items-center gap-2 px-3 py-1.5 bg-slate-100 rounded-lg">
                  <div className="flex items-center gap-1.5">
                    <div className={`w-2 h-2 rounded-full ${
                      systemHealth.services?.ollama === 'connected' 
                        ? 'bg-green-500' 
                        : 'bg-red-500'
                    }`} />
                    <span className="text-xs text-slate-600">Ollama</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className={`w-2 h-2 rounded-full ${
                      systemHealth.services?.file_watcher === 'active' 
                        ? 'bg-green-500' 
                        : 'bg-red-500'
                    }`} />
                    <span className="text-xs text-slate-600">Agent</span>
                  </div>
                </div>
              )}

              {/* WebSocket Status */}
              <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg ${
                isConnected 
                  ? 'bg-green-50 text-green-700' 
                  : 'bg-red-50 text-red-700'
              }`}>
                <div className={`w-2 h-2 rounded-full ${
                  isConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'
                }`} />
                <span className="text-sm font-medium">
                  {isConnected ? 'Live' : 'Offline'}
                </span>
              </div>

              {/* Dark/Light Mode Toggle */}
              <button
                onClick={() => setDarkMode(!darkMode)}
                className={`p-2 ${darkMode ? 'text-yellow-400' : 'text-slate-600'} hover:bg-slate-100 rounded-lg transition-colors`}
                title={darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
              >
                {darkMode ? <Zap className="w-5 h-5" /> : <Sparkles className="w-5 h-5" />}
              </button>
              {/* Settings Button */}
              <button
                onClick={() => setShowSettings(!showSettings)}
                className={`p-2 ${darkMode ? 'text-gray-300' : 'text-slate-600'} hover:bg-slate-100 rounded-lg transition-colors`}
                title="Settings"
              >
                <Settings className="w-5 h-5" />
              </button>
              {/* Info Button */}
              <button
                className={`p-2 ${darkMode ? 'text-gray-300' : 'text-slate-600'} hover:bg-slate-100 rounded-lg transition-colors`}
                title="Help"
              >
                <Info className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {/* Notification Center */}
        <NotificationCenter 
          notifications={notifications} 
          onRemove={removeNotification}
          onClearAll={clearAllNotifications}
        />

        {/* Dashboard View */}
        {activeView === 'dashboard' && (
          <>
            {/* Hero Section */}
            <div className={`rounded-xl shadow-lg mb-8 p-8 flex flex-col items-center justify-center text-center sexy-card ${darkMode ? 'bg-gradient-to-br from-indigo-900 via-purple-900 to-gray-900' : 'bg-gradient-to-br from-blue-100 via-indigo-100 to-purple-100'}`}>
              <h2 className={`text-4xl font-extrabold mb-4 sexy-animated-gradient bg-clip-text text-transparent`}>Agentic JSON Transformation for Fintech</h2>
              <p className={`text-lg mb-6 ${darkMode ? 'text-gray-300' : 'text-slate-700'}`}>Empower your data workflows with AI-driven, real-time, privacy-first JSON transformation. Built for Udgama 2025 Hackathon.</p>
              <button
                onClick={() => setActiveView('transformations')}
                className={`px-8 py-3 rounded-full font-semibold text-lg shadow-lg transition-all duration-300 sexy-btn ${darkMode ? 'bg-purple-700 hover:bg-indigo-700 text-white' : 'bg-blue-600 hover:bg-indigo-600 text-white'} sexy-bounce`}
              >
                Get Started
              </button>
            </div>

            {/* Top Section - Agent Monitor & File Manager */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
              {/* Agent Monitor - 1 column */}
              <div className="lg:col-span-1">
                <AgentMonitor />
              </div>

              {/* File Manager - 2 columns */}
              <div className="lg:col-span-2">
                <FileManager onFileSelect={handleFileSelect} />
              </div>
            </div>

            {/* Bottom Section - JSON & JOLT Viewers */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              {/* JSON Viewer */}
              <JSONViewer file={selectedFile} />

              {/* JOLT Viewer */}
              <JOLTViewer 
                jolt={currentJolt} 
                onApprove={() => console.log('Approve JOLT')}
                onReject={() => console.log('Reject JOLT')}
              />
            </div>

            {/* Info Panel */}
            <div className={`rounded-xl shadow-lg border p-6 ${darkMode ? 'bg-gray-900 border-gray-700' : 'bg-white border-slate-200'}`}>
              <div className="flex items-start gap-4">
                <div className={`p-3 ${darkMode ? 'bg-purple-900' : 'bg-blue-100'} rounded-lg`}>
                  <Zap className={`w-6 h-6 ${darkMode ? 'text-purple-400' : 'text-blue-600'}`} />
                </div>
                <div className="flex-1">
                  <h3 className={`text-lg font-bold mb-3 ${darkMode ? 'text-white' : 'text-slate-800'}`}>🤖 How JSONGenie Works</h3>
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                    <div className={`p-4 rounded-lg ${darkMode ? 'bg-gradient-to-br from-gray-800 to-blue-900' : 'bg-gradient-to-br from-blue-50 to-blue-100'}`}>
                      <div className="text-3xl mb-2">📂</div>
                      <h4 className={`font-semibold mb-1 text-sm ${darkMode ? 'text-white' : 'text-slate-800'}`}>1. Upload Files</h4>
                      <p className={`text-xs ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>Upload input and target JSON files to the workspace</p>
                    </div>
                    <div className={`p-4 rounded-lg ${darkMode ? 'bg-gradient-to-br from-gray-800 to-green-900' : 'bg-gradient-to-br from-green-50 to-green-100'}`}>
                      <div className="text-3xl mb-2">👁️</div>
                      <h4 className={`font-semibold mb-1 text-sm ${darkMode ? 'text-white' : 'text-slate-800'}`}>2. Agent Monitors</h4>
                      <p className={`text-xs ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>File watcher detects changes automatically in real-time</p>
                    </div>
                    <div className={`p-4 rounded-lg ${darkMode ? 'bg-gradient-to-br from-gray-800 to-purple-900' : 'bg-gradient-to-br from-purple-50 to-purple-100'}`}>
                      <div className="text-3xl mb-2">🧠</div>
                      <h4 className={`font-semibold mb-1 text-sm ${darkMode ? 'text-white' : 'text-slate-800'}`}>3. AI Analyzes</h4>
                      <p className={`text-xs ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>Ollama analyzes changes and calculates confidence score</p>
                    </div>
                    <div className={`p-4 rounded-lg ${darkMode ? 'bg-gradient-to-br from-gray-800 to-orange-900' : 'bg-gradient-to-br from-orange-50 to-orange-100'}`}>
                      <div className="text-3xl mb-2">⚡</div>
                      <h4 className={`font-semibold mb-1 text-sm ${darkMode ? 'text-white' : 'text-slate-800'}`}>4. Auto-Generate</h4>
                      <p className={`text-xs ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>JOLT specs generated and updated automatically</p>
                    </div>
                  </div>

                  {/* Stats */}
                  <div className="mt-6 grid grid-cols-3 gap-4">
                    <div className={`text-center p-3 rounded-lg ${darkMode ? 'bg-gray-800' : 'bg-slate-50'}`}>
                      <div className={`text-2xl font-bold ${darkMode ? 'text-blue-400' : 'text-blue-600'}`}>{notifications.filter(n => n.type === 'success').length}</div>
                      <div className={`text-xs mt-1 ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>Successful Updates</div>
                    </div>
                    <div className={`text-center p-3 rounded-lg ${darkMode ? 'bg-gray-800' : 'bg-slate-50'}`}>
                      <div className={`text-2xl font-bold ${darkMode ? 'text-green-400' : 'text-green-600'}`}>{systemHealth?.services?.websocket || '0'}</div>
                      <div className={`text-xs mt-1 ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>Active Connections</div>
                    </div>
                    <div className={`text-center p-3 rounded-lg ${darkMode ? 'bg-gray-800' : 'bg-slate-50'}`}>
                      <div className={`text-2xl font-bold ${darkMode ? 'text-purple-400' : 'text-purple-600'}`}>{notifications.filter(n => n.type === 'warning').length}</div>
                      <div className={`text-xs mt-1 ${darkMode ? 'text-gray-300' : 'text-slate-600'}`}>Pending Reviews</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </>
  )}

        {/* Transformations View */}
        {activeView === 'transformations' && (
          <div className="bg-white rounded-xl shadow-lg border border-slate-200 p-6">
            <h2 className="text-xl font-bold text-slate-800 mb-4">
              Active Transformations
            </h2>
            <p className="text-slate-600">
              Transformation history and management coming soon...
            </p>
          </div>
        )}

        {/* History View */}
        {activeView === 'history' && (
          <div className="bg-white rounded-xl shadow-lg border border-slate-200 p-6">
            <h2 className="text-xl font-bold text-slate-800 mb-4">
              Transformation History
            </h2>
            <p className="text-slate-600">
              View past transformations and their performance metrics...
            </p>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="mt-auto py-6 border-t border-slate-200 bg-white">
        <div className="container mx-auto px-4">
          <div className="flex items-center justify-between text-sm text-slate-600">
            <div>
              <p>
                Built for <strong>Udgama 2025</strong> – AI Fintech Hackathon
              </p>
              <p className="text-xs mt-1">
                Powered by Ollama (Local LLM) • No API costs • Complete privacy
              </p>
            </div>
            <div className="text-right">
              <p className="font-semibold">JSONGenie v2.0</p>
              <p className="text-xs mt-1">Agentic AI • Real-time • Adaptive</p>
            </div>
          </div>
        </div>
      </footer>

      {/* Settings Modal (if shown) */}
      {showSettings && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-2xl p-6 max-w-md w-full mx-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-slate-800">Settings</h3>
              <button
                onClick={() => setShowSettings(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                ✕
              </button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Auto-update Threshold
                </label>
                <input
                  type="range"
                  min="0.5"
                  max="1.0"
                  step="0.05"
                  defaultValue="0.9"
                  className="w-full"
                />
                <p className="text-xs text-slate-500 mt-1">
                  Confidence threshold for automatic JOLT updates
                </p>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  Notification Duration
                </label>
                <select className="w-full px-3 py-2 border border-slate-300 rounded-lg">
                  <option value="3000">3 seconds</option>
                  <option value="5000" selected>5 seconds</option>
                  <option value="10000">10 seconds</option>
                </select>
              </div>
              <button
                onClick={() => setShowSettings(false)}
                className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                Save Settings
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;