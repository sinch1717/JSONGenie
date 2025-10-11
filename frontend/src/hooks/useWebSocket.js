import { useEffect, useState, useCallback, useRef } from 'react';
import WebSocketClient from '../services/websocket';

export function useWebSocket(url) {
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState(null);
  const [agentEvents, setAgentEvents] = useState([]);
  const wsClient = useRef(null);

  useEffect(() => {
    // Initialize WebSocket client
    wsClient.current = new WebSocketClient(url);

    // Connect
    wsClient.current.connect()
      .then(() => setIsConnected(true))
      .catch(error => console.error('WebSocket connection failed:', error));

    // Listen to connection status
    wsClient.current.on('connection:established', (data) => {
      console.log('Connection established:', data);
      setIsConnected(true);
    });

    // Listen to all agent events
    wsClient.current.on('agent:*', (data) => {
      setAgentEvents(prev => [{
        ...data,
        timestamp: new Date().toISOString()
      }, ...prev].slice(0, 50)); // Keep last 50 events
    });

    // Listen to all messages
    wsClient.current.on('*', (message) => {
      setLastMessage(message);
    });

    // Cleanup on unmount
    return () => {
      wsClient.current?.disconnect();
    };
  }, [url]);

  const subscribe = useCallback((eventType, callback) => {
    return wsClient.current?.on(eventType, callback);
  }, []);

  const send = useCallback((data) => {
    wsClient.current?.send(data);
  }, []);

  return {
    isConnected,
    lastMessage,
    agentEvents,
    subscribe,
    send,
    clearEvents: () => setAgentEvents([])
  };
}

// Specialized hook for agent monitoring
export function useAgentMonitor() {
  const { isConnected, agentEvents, subscribe } = useWebSocket('ws://localhost:8000/ws');
  const [agentStatus, setAgentStatus] = useState('idle');
  const [currentActivity, setCurrentActivity] = useState(null);

  useEffect(() => {
    // Subscribe to specific agent events
    const unsubscribers = [];

    unsubscribers.push(subscribe('agent:started', (data) => {
      setAgentStatus('active');
      setCurrentActivity('Monitoring file system...');
    }));

    unsubscribers.push(subscribe('agent:file_detected', (data) => {
      setCurrentActivity(`File detected: ${data.file}`);
    }));

    unsubscribers.push(subscribe('agent:analyzing', (data) => {
      setCurrentActivity(`Analyzing ${data.use_case} v${data.version}`);
    }));

    unsubscribers.push(subscribe('agent:generating_jolt', (data) => {
      setCurrentActivity(`Generating JOLT for ${data.use_case}`);
    }));

    unsubscribers.push(subscribe('agent:auto_updated', (data) => {
      setCurrentActivity(`Auto-updated ${data.use_case} successfully`);
    }));

    unsubscribers.push(subscribe('agent:error', (data) => {
      setAgentStatus('error');
      setCurrentActivity(`Error: ${data.error}`);
    }));

    unsubscribers.push(subscribe('agent:manual_review_required', (data) => {
      setCurrentActivity(`Manual review needed: ${data.use_case}`);
    }));

    // Cleanup
    return () => {
      unsubscribers.forEach(unsub => unsub && unsub());
    };
  }, [subscribe]);

  return {
    isConnected,
    agentStatus,
    currentActivity,
    agentEvents
  };
}