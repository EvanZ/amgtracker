<template>
  <div class="websocket-test-view">
    <h1>WebSocket Test</h1>
    
    <div class="connection-status" :class="{ connected: websocketService.isConnected }">
      <div class="status-indicator">
        <i :class="websocketService.isConnected ? 'fas fa-check-circle' : 'fas fa-times-circle'"></i>
        <span>{{ connectionStatus }}</span>
      </div>
      <div class="status-actions">
        <button v-if="!websocketService.isConnected" @click="reconnect" class="btn btn-primary">
          <i class="fas fa-sync"></i> Reconnect
        </button>
        <button @click="clearNotifications" class="btn btn-secondary">
          <i class="fas fa-trash"></i> Clear Notifications
        </button>
      </div>
    </div>
    
    <div class="test-section card">
      <h2>Send Test Notification</h2>
      <p class="description">
        This will send a request to the server, which will wait for the specified delay
        and then send a notification back through the WebSocket connection.
      </p>
      
      <div class="form-group">
        <label for="message">Notification Message:</label>
        <input 
          type="text" 
          id="message" 
          v-model="message" 
          placeholder="Enter a message"
          class="form-control"
        />
      </div>
      
      <div class="form-group">
        <label for="delay">Delay (seconds): {{ delay }}s</label>
        <div class="slider-container">
          <input 
            type="range" 
            id="delay" 
            v-model="delay" 
            min="1" 
            max="30" 
            step="1"
            class="slider"
          />
          <div class="slider-values">
            <span>1s</span>
            <span>30s</span>
          </div>
        </div>
      </div>
      
      <div class="form-group">
        <label for="notification-type">Notification Type:</label>
        <select id="notification-type" v-model="notificationType" class="form-control">
          <option value="info">Info</option>
          <option value="success">Success</option>
          <option value="warning">Warning</option>
          <option value="error">Error</option>
        </select>
      </div>
      
      <button 
        @click="sendTestNotification" 
        class="btn btn-primary"
        :disabled="isSending || !websocketService.isConnected"
      >
        <i :class="isSending ? 'fas fa-spinner fa-spin' : 'fas fa-paper-plane'"></i>
        {{ isSending ? 'Sending...' : 'Send Test Notification' }}
      </button>
    </div>
    
    <div v-if="testHistory.length > 0" class="test-history card">
      <h2>Test History</h2>
      <div class="test-results">
        <div v-for="(result, index) in testHistory" :key="index" class="result-item">
          <div class="result-time">{{ formatTimestamp(result.timestamp) }}</div>
          <div class="result-details">
            <span class="result-message">{{ result.message }}</span>
            <span class="result-delay">Delay: {{ result.delay }}s</span>
            <span :class="['result-type', result.type]">{{ result.type }}</span>
            <span :class="['result-status', result.status]">{{ result.status }}</span>
          </div>
        </div>
      </div>
      
      <button @click="clearHistory" class="btn btn-secondary">
        <i class="fas fa-trash"></i> Clear History
      </button>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { websocketService } from '../services/websocket'
import { notificationService } from '../services/notification'
import { api } from '../services/api'

export default {
  name: 'WebSocketTestView',
  setup() {
    // Form state
    const message = ref('This is a test notification')
    const delay = ref(5)
    const notificationType = ref('info')
    const isSending = ref(false)
    const testHistory = ref([])
    
    // Computed connection status text
    const connectionStatus = computed(() => {
      if (websocketService.isConnecting.value) {
        return 'Connecting...'
      }
      if (websocketService.isConnected.value) {
        return 'Connected'
      }
      if (websocketService.connectionError.value) {
        return `Disconnected: ${websocketService.connectionError.value}`
      }
      return 'Disconnected'
    })
    
    // Initialize when component mounts
    onMounted(() => {
      // Ensure WebSocket is connected
      if (!websocketService.isConnected.value && !websocketService.isConnecting.value) {
        websocketService.connect()
      }
    })
    
    // Clear notifications
    const clearNotifications = () => {
      notificationService.clearAll()
    }
    
    // Reconnect to WebSocket server
    const reconnect = () => {
      websocketService.connect()
    }
    
    // Send a test notification
    const sendTestNotification = async () => {
      // Validate input
      if (!message.value.trim()) {
        notificationService.error('Please enter a message')
        return
      }
      
      if (isSending.value) return
      isSending.value = true
      
      try {
        // Create history entry
        const historyEntry = {
          message: message.value,
          delay: delay.value,
          type: notificationType.value,
          timestamp: Date.now(),
          status: 'pending'
        }
        
        // Add to history
        testHistory.value.unshift(historyEntry)
        
        // Send request to server
        const response = await api.post('/notifications/test', null, {
          params: {
            delay: delay.value,
            message: message.value,
            level: notificationType.value
          }
        })
        
        // Update history entry status
        historyEntry.status = 'scheduled'
        
        // Show confirmation
        notificationService.info(`Notification scheduled with ${delay.value}s delay`)
      } catch (error) {
        console.error('Failed to send test notification:', error)
        
        // Update last history entry if it exists
        if (testHistory.value.length > 0) {
          testHistory.value[0].status = 'failed'
        }
        
        // Show error
        notificationService.error('Failed to send notification: ' + (error.message || 'Unknown error'))
      } finally {
        isSending.value = false
      }
    }
    
    // Format timestamp
    const formatTimestamp = (timestamp) => {
      return new Date(timestamp).toLocaleTimeString()
    }
    
    // Clear history
    const clearHistory = () => {
      testHistory.value = []
    }

    return {
      message,
      delay,
      notificationType,
      isSending,
      testHistory,
      connectionStatus,
      websocketService,
      clearNotifications,
      reconnect,
      sendTestNotification,
      formatTimestamp,
      clearHistory
    }
  }
}
</script>

<style scoped>
.websocket-test-view {
  max-width: 800px;
  margin: 0 auto;
}

h1 {
  font-family: 'Cinzel', serif;
  margin-bottom: 1.5rem;
  text-align: center;
}

h2 {
  font-family: 'Cinzel', serif;
  font-size: 1.4rem;
  margin-bottom: 1rem;
}

.card {
  background-color: var(--secondary-color);
  border-radius: 8px;
  padding: 2rem;
  margin-bottom: 2rem;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.description {
  margin-bottom: 1.5rem;
  color: var(--light-text);
}

.connection-status {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  padding: 1rem 1.5rem;
  margin-bottom: 2rem;
  border-radius: 8px;
  background-color: rgba(194, 0, 0, 0.2);
  color: var(--accent-color);
}

.connection-status.connected {
  background-color: rgba(0, 128, 0, 0.2);
  color: #00c853;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.status-indicator i {
  font-size: 1.5rem;
}

.status-actions {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.form-group {
  margin-bottom: 1.5rem;
}

label {
  display: block;
  margin-bottom: 0.5rem;
  font-weight: 600;
}

.form-control {
  width: 100%;
  padding: 0.7rem;
  border-radius: 4px;
  border: 1px solid #444;
  background-color: #222;
  color: white;
  font-size: 1rem;
}

.slider-container {
  position: relative;
}

.slider {
  width: 100%;
  cursor: pointer;
  appearance: none;
  height: 4px;
  border-radius: 2px;
  background: #444;
  outline: none;
  margin: 10px 0;
}

.slider::-webkit-slider-thumb {
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--accent-color);
  cursor: pointer;
}

.slider-values {
  display: flex;
  justify-content: space-between;
  font-size: 0.8rem;
  color: #999;
}

.test-history {
  max-height: 400px;
  overflow-y: auto;
}

.test-results {
  margin-bottom: 1.5rem;
}

.result-item {
  padding: 1rem;
  margin-bottom: 1rem;
  border-radius: 4px;
  background-color: rgba(255, 255, 255, 0.05);
  display: flex;
  flex-direction: column;
}

.result-time {
  font-size: 0.85rem;
  color: #999;
  margin-bottom: 0.5rem;
}

.result-details {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.result-message {
  font-weight: 500;
}

.result-delay, 
.result-type,
.result-status {
  font-size: 0.85rem;
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  background-color: rgba(255, 255, 255, 0.1);
}

.result-type {
  text-transform: capitalize;
}

.result-type.info {
  background-color: rgba(33, 150, 243, 0.2);
  color: #90caf9;
}

.result-type.success {
  background-color: rgba(0, 200, 83, 0.2);
  color: #69f0ae;
}

.result-type.warning {
  background-color: rgba(249, 168, 37, 0.2);
  color: #ffd54f;
}

.result-type.error {
  background-color: rgba(194, 0, 0, 0.2);
  color: #ff8a80;
}

.result-status.pending {
  background-color: rgba(255, 193, 7, 0.2);
  color: #ffd54f;
}

.result-status.scheduled {
  background-color: rgba(33, 150, 243, 0.2);
  color: #90caf9;
}

.result-status.failed {
  background-color: rgba(194, 0, 0, 0.2);
  color: #ff8a80;
}

@media (max-width: 600px) {
  .form-group {
    margin-bottom: 1rem;
  }
  
  .card {
    padding: 1.5rem;
  }
  
  .result-details {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.2rem;
  }
  
  .connection-status {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .status-actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style> 