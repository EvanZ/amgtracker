/**
 * WebSocket service for real-time communication
 */
import { ref, shallowRef } from 'vue'

// WebSocket connection state
const socket = shallowRef(null)
const isConnected = ref(false)
const connectionError = ref(null)
const lastMessage = ref(null)
const listeners = ref({})
const reconnectAttempts = ref(0)
const maxReconnectAttempts = 5
const reconnectTimeout = ref(null)
const isConnecting = ref(false)

// Get the base URL from API URL (replacing http with ws and removing trailing slash)
const getWebSocketUrl = () => {
  const apiUrl = new URL(import.meta.env.VITE_API_URL || '/api', window.location.origin).href
  return apiUrl.replace(/^http/, 'ws').replace(/\/$/, '') + '/ws'
}

/**
 * Connect to the WebSocket server
 */
const connect = () => {
  // Don't connect if already connecting or connected
  if (isConnecting.value || (socket.value && socket.value.readyState === WebSocket.OPEN)) {
    console.log('WebSocket already connected or connecting')
    return false
  }
  
  try {
    isConnecting.value = true
    
    // Clear any existing reconnect timeout
    if (reconnectTimeout.value) {
      clearTimeout(reconnectTimeout.value)
      reconnectTimeout.value = null
    }
    
    // Close existing connection if any
    if (socket.value && socket.value.readyState !== WebSocket.CLOSED) {
      socket.value.close()
    }

    // Reset state
    isConnected.value = false
    connectionError.value = null
    lastMessage.value = null

    // Create new WebSocket connection
    const wsUrl = getWebSocketUrl()
    console.log(`Connecting to WebSocket: ${wsUrl}`)
    
    const ws = new WebSocket(wsUrl)
    socket.value = ws

    // Set up event handlers
    ws.onopen = () => {
      console.log('WebSocket connected successfully')
      isConnected.value = true
      isConnecting.value = false
      connectionError.value = null
      reconnectAttempts.value = 0 // Reset reconnect attempts on successful connection
    }

    ws.onclose = (event) => {
      console.log(`WebSocket disconnected: ${event.code} - ${event.reason}`)
      isConnected.value = false
      isConnecting.value = false
      
      // Attempt reconnection after delay (but with a limit)
      if (reconnectAttempts.value < maxReconnectAttempts) {
        reconnectAttempts.value++
        
        // Use an increasing backoff delay
        const delay = Math.min(5000 * Math.pow(1.5, reconnectAttempts.value - 1), 30000)
        
        console.log(`Scheduling reconnect attempt ${reconnectAttempts.value}/${maxReconnectAttempts} in ${delay}ms`)
        
        reconnectTimeout.value = setTimeout(() => {
          if (!isConnected.value && !isConnecting.value) {
            console.log(`Attempting WebSocket reconnection (${reconnectAttempts.value}/${maxReconnectAttempts})...`)
            connect()
          }
        }, delay)
      } else {
        console.log(`Maximum reconnection attempts (${maxReconnectAttempts}) reached. Giving up.`)
        connectionError.value = 'Connection failed after maximum reconnect attempts'
      }
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
      connectionError.value = 'Connection error'
      isConnecting.value = false
    }

    ws.onmessage = (event) => {
      try {
        // Try to parse the message
        let message
        try {
          message = JSON.parse(event.data)
        } catch (parseErr) {
          console.error('Failed to parse WebSocket message:', parseErr, event.data)
          return
        }
        
        // Validate message
        if (!message || typeof message !== 'object') {
          console.error('Invalid WebSocket message format, expected object:', message)
          return
        }
        
        console.log('WebSocket message received:', message)
        lastMessage.value = message
        
        // Notify listeners for specific message type
        if (message.type && listeners.value[message.type]) {
          listeners.value[message.type].forEach(callback => {
            try {
              callback(message)
            } catch (err) {
              console.error('Error in WebSocket message handler:', err)
            }
          })
        }
        
        // Notify general listeners
        if (listeners.value['all']) {
          listeners.value['all'].forEach(callback => {
            try {
              callback(message)
            } catch (err) {
              console.error('Error in WebSocket general handler:', err)
            }
          })
        }
      } catch (err) {
        console.error('Error handling WebSocket message:', err)
      }
    }
    
    return true
  } catch (err) {
    console.error('Error connecting to WebSocket:', err)
    connectionError.value = err.message
    isConnecting.value = false
    return false
  }
}

/**
 * Disconnect from the WebSocket server
 */
const disconnect = () => {
  // Clear any reconnect timeout
  if (reconnectTimeout.value) {
    clearTimeout(reconnectTimeout.value)
    reconnectTimeout.value = null
  }
  
  if (socket.value) {
    try {
      socket.value.close()
    } catch (e) {
      console.error('Error closing WebSocket:', e)
    }
    socket.value = null
    isConnected.value = false
    isConnecting.value = false
  }
}

/**
 * Send a message to the WebSocket server
 */
const sendMessage = (message) => {
  if (!socket.value || socket.value.readyState !== WebSocket.OPEN) {
    console.error('WebSocket not connected, cannot send message')
    return false
  }
  
  try {
    const payload = typeof message === 'string' ? message : JSON.stringify(message)
    socket.value.send(payload)
    return true
  } catch (err) {
    console.error('Error sending WebSocket message:', err)
    return false
  }
}

/**
 * Add a message listener for a specific message type
 */
const addListener = (type, callback) => {
  if (!type || typeof callback !== 'function') {
    console.error('Invalid WebSocket listener parameters')
    return () => {}
  }
  
  if (!listeners.value[type]) {
    listeners.value[type] = []
  }
  
  // Don't add the same callback twice
  if (!listeners.value[type].includes(callback)) {
    listeners.value[type].push(callback)
  }
  
  // Return a function to remove this listener
  return () => removeListener(type, callback)
}

/**
 * Remove a specific message listener
 */
const removeListener = (type, callback) => {
  if (!listeners.value[type]) return
  
  const index = listeners.value[type].indexOf(callback)
  if (index >= 0) {
    listeners.value[type].splice(index, 1)
  }
}

/**
 * Remove all listeners for a specific type
 */
const removeAllListeners = (type) => {
  if (type) {
    listeners.value[type] = []
  } else {
    // Reset all listeners
    listeners.value = {}
  }
}

// Ping to keep connection alive
let pingInterval = null
const startPingInterval = () => {
  stopPingInterval() // Clear any existing interval
  
  // Send ping every 30 seconds to keep connection alive
  pingInterval = setInterval(() => {
    if (isConnected.value) {
      sendMessage({ type: 'ping', timestamp: Date.now() })
    }
  }, 30000)
}

const stopPingInterval = () => {
  if (pingInterval) {
    clearInterval(pingInterval)
    pingInterval = null
  }
}

export const websocketService = {
  socket,
  isConnected,
  isConnecting,
  connectionError,
  lastMessage,
  connect,
  disconnect,
  sendMessage,
  addListener,
  removeListener,
  removeAllListeners,
  startPingInterval,
  stopPingInterval
} 
