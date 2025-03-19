<template>
  <div class="app">
    <header>
      <div class="logo">
        <h1>AngryMetalGuy Tracker</h1>
      </div>
      <nav>
        <router-link to="/">Home</router-link>
        <router-link to="/playlists">Playlists</router-link>
        <router-link to="/websocket-test">WebSocket Test</router-link>
      </nav>
    </header>
    
    <main>
      <router-view />
    </main>
    
    <footer>
      <p>© {{ currentYear }} AngryMetalGuy Tracker | A tracker for the best new metal releases</p>
    </footer>

    <!-- Notifications -->
    <NotificationContainer />
  </div>
</template>

<script>
import NotificationContainer from './components/NotificationContainer.vue'
import { websocketService } from './services/websocket'
import { notificationService } from './services/notification'
import { onMounted, onUnmounted, computed } from 'vue'

export default {
  name: 'App',
  components: {
    NotificationContainer
  },
  setup() {
    // Compute current year for footer
    const currentYear = computed(() => new Date().getFullYear())
    
    // WebSocket notification listener
    let notificationUnsubscribe = null

    onMounted(() => {
      console.log('App mounted - clearing notifications and setting up WebSocket')
      
      // Clear any existing notifications immediately
      notificationService.clearAll()
      
      // Initialize WebSocket connection
      websocketService.connect()
      
      // Start ping interval to keep connection alive
      websocketService.startPingInterval()
      
      // Listen for notification messages
      notificationUnsubscribe = websocketService.addListener('notification', (message) => {
        console.log('WebSocket notification received:', message)
        
        // Skip if message is invalid
        if (!message) {
          console.warn('Received null notification message - ignoring')
          return
        }
        
        if (typeof message !== 'object') {
          console.warn('Received non-object notification message - ignoring')
          return
        }
        
        if (!message.message) {
          console.warn('Received notification without message - ignoring')
          return
        }
        
        if (typeof message.message !== 'string') {
          console.warn('Received notification with non-string message - ignoring')
          return
        }
        
        if (message.message.trim() === '') {
          console.warn('Received notification with empty message - ignoring')
          return
        }
        
        // Add notification
        notificationService.add({
          type: message.level || 'info',
          message: message.message,
          title: message.title || undefined,
          duration: message.duration || 5000
        })
      })
    })
    
    onUnmounted(() => {
      console.log('App unmounting - cleaning up WebSocket and notifications')
      
      // Clean up listeners and connections
      if (notificationUnsubscribe) {
        notificationUnsubscribe()
      }
      
      // Stop ping interval
      websocketService.stopPingInterval()
      
      // Disconnect WebSocket
      websocketService.disconnect()
      
      // Clear any lingering notifications
      notificationService.clearAll()
    })

    return {
      currentYear
    }
  }
}
</script>

<style>
/* Global styles */
:root {
  --primary-color: #1a1a1a;
  --secondary-color: #333;
  --accent-color: #c20000;
  --text-color: #f0f0f0;
  --light-text: #dddddd;
  --border-color: #444;
  --error-color: #ffffff;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Raleway', sans-serif;
  background-color: var(--primary-color);
  color: var(--text-color);
  line-height: 1.6;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

header {
  background-color: var(--secondary-color);
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.3);
}

header .logo h1 {
  font-family: 'Cinzel', serif;
  font-weight: 700;
  font-size: 1.5rem;
  color: var(--text-color);
  text-shadow: 1px 1px 3px rgba(0, 0, 0, 0.5);
}

nav {
  display: flex;
  gap: 1.5rem;
}

nav a {
  color: var(--text-color);
  text-decoration: none;
  font-weight: bold;
  transition: color 0.3s ease;
}

nav a:hover,
nav a.router-link-active {
  color: #ffffff;
  text-decoration: underline;
}

main {
  flex: 1;
  padding: 2rem;
  max-width: 1200px;
  margin: 0 auto;
  width: 100%;
}

footer {
  background-color: var(--secondary-color);
  padding: 1rem;
  text-align: center;
  font-size: 0.875rem;
  color: var(--light-text);
}

/* Responsive adjustments */
@media (max-width: 768px) {
  header {
    flex-direction: column;
    padding: 1rem;
  }
  
  header .logo {
    margin-bottom: 1rem;
  }
  
  nav {
    width: 100%;
    justify-content: space-around;
  }
  
  main {
    padding: 1rem;
  }
}

.btn {
  padding: 0.6rem 1.2rem;
  border: none;
  border-radius: 4px;
  font-size: 1rem;
  cursor: pointer;
  transition: all 0.3s ease;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
}

.btn-primary {
  background-color: var(--accent-color);
  color: white;
  border: none;
}

.btn-primary:hover {
  background-color: rgba(194, 0, 0, 0.8); /* Slightly transparent red for hover */
  transform: translateY(-2px);
}

.btn-secondary {
  background-color: transparent;
  color: white;
  border: 1px solid white;
}

.btn-secondary:hover {
  background-color: rgba(255, 255, 255, 0.2);
  transform: translateY(-2px);
}
</style> 