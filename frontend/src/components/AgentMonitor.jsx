import React from 'react';
import { useAgentMonitor } from '../hooks/useWebSocket';
import { Activity, CheckCircle, AlertCircle, Clock, FileText } from 'lucide-react';

function AgentMonitor() {
  const { isConnected, agentStatus, currentActivity, agentEvents } = useAgentMonitor();

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return 'text-green-600 bg-green-50';
      case 'idle': return 'text-gray-600 bg-gray-50';
      case 'error': return 'text-red-600 bg-red-50';
      default: return 'text-gray-600 bg-gray-50';
    }
  };

  const getEventIcon = (eventType) => {
    if (eventType.includes('auto_updated')) return <CheckCircle className="w-4 h-4 text-green-600" />;
    if (eventType.includes('error')) return <AlertCircle className="w-4 h-4 text-red-600" />;
    if (eventType.includes('generating')) return <Clock className="w-4 h-4 text-blue-600" />;
    return <FileText className="w-4 h-4 text-gray-600" />;
  };

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString();
  };

  return (
    <div className="bg-white rounded-xl shadow-lg border border-slate-200 p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-blue-100 rounded-lg">
            <Activity className="w-6 h-6 text-blue-600" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-800">Agent Monitor</h2>
            <p className="text-sm text-slate-600">Real-time file system monitoring</p>
          </div>
        </div>

        {/* Connection Status */}
        <div className="flex items-center gap-2">
          <div className={`w-3 h-3 rounded-full ${isConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
          <span className="text-sm font-medium text-slate-700">
            {isConnected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
      </div>

      {/* Agent Status */}
      <div className="mb-6">
        <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg ${getStatusColor(agentStatus)}`}>
          <span className="font-semibold text-sm uppercase">{agentStatus}</span>
        </div>
        {currentActivity && (
          <p className="mt-3 text-sm text-slate-600">{currentActivity}</p>
        )}
      </div>

      {/* Activity Feed */}
      <div>
        <h3 className="text-sm font-semibold text-slate-700 mb-3">Recent Activity</h3>
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {agentEvents.length === 0 ? (
            <p className="text-sm text-slate-400 text-center py-8">No activity yet</p>
          ) : (
            agentEvents.map((event, index) => (
              <div
                key={index}
                className="flex items-start gap-3 p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors"
              >
                <div className="mt-0.5">
                  {getEventIcon(event.type)}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-800 truncate">
                    {event.type?.replace('agent:', '').replace(/_/g, ' ')}
                  </p>
                  {event.use_case && (
                    <p className="text-xs text-slate-600 mt-0.5">
                      {event.use_case} {event.version && `v${event.version}`}
                    </p>
                  )}
                  {event.changes && event.changes.length > 0 && (
                    <p className="text-xs text-blue-600 mt-1">
                      {event.changes.length} change{event.changes.length > 1 ? 's' : ''} detected
                    </p>
                  )}
                </div>
                <span className="text-xs text-slate-400 whitespace-nowrap">
                  {formatTimestamp(event.timestamp)}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

export default AgentMonitor;