<template>
  <div class="app">
    <header>
      <div class="logo">
        <h1>AngryMetalGuy Tracker</h1>
      </div>
      <nav>
        <router-link to="/">Home</router-link>
        <router-link to="/playlists">Playlists</router-link>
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
import { useAlbumsStore } from './store/albums'
import { onMounted, onUnmounted, computed, ref } from 'vue'

export default {
  name: 'App',
  components: {
    NotificationContainer
  },
  setup() {
    // Compute current year for footer
    const currentYear = computed(() => new Date().getFullYear())
    
    // Initialize albums store
    const albumsStore = useAlbumsStore()
    
    // Track recently added albums for highlight animation
    const recentlyAddedAlbumId = ref(null)
    
    // WebSocket notification listeners
    let notificationUnsubscribe = null
    let newAlbumUnsubscribe = null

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
      
      // Listen for new album messages
      newAlbumUnsubscribe = websocketService.addListener('new_album', async (message) => {
        console.log('New album notification received:', message)
        
        // Skip if message is invalid
        if (!message || typeof message !== 'object') {
          console.warn('Received invalid new_album message - ignoring')
          return
        }
        
        // Ensure album data is present
        if (!message.album_id || !message.band_name || !message.album_name) {
          console.warn('Received incomplete new_album message - ignoring')
          return
        }
        
        // Show notification about the new album with longer duration
        notificationService.success(
          `New album added: ${message.band_name} - ${message.album_name}${message.rating ? ` (Rating: ${message.rating.toFixed(1)})` : ''}`,
          {
            title: 'New Album Added!',
            duration: 10000,
            dismissible: true,
            data: { albumId: message.album_id }
          }
        )
        
        try {
          // Fetch the album details
          await albumsStore.fetchAlbumDetails(message.album_id)
          
          // Reset page to 1 to ensure we can see the new album
          albumsStore.setPage(1)
          
          // Set this album ID to be highlighted with animation
          recentlyAddedAlbumId.value = message.album_id
          
          // Clear the highlight after animation completes
          setTimeout(() => {
            recentlyAddedAlbumId.value = null
          }, 10000) // 10 seconds highlight
          
          // If the album has a high rating (4.0 or higher), update the score safety badge
          if (message.has_high_rating && message.rating >= 4.0) {
            console.log('Album has high rating, triggering score safety update')
            // Create a custom event to notify HomeView to update score safety
            const scoreSafetyUpdateEvent = new CustomEvent('score-safety:update')
            document.dispatchEvent(scoreSafetyUpdateEvent)
          }
        } catch (error) {
          console.error('Error fetching new album details:', error)
          notificationService.error(
            `Failed to load new album: ${error.message}`,
            { title: 'Error Loading Album' }
          )
        }
      })
      
      // Listen for scraping finished messages
      websocketService.addListener('scraping_finished', (message) => {
        console.log('Scraping finished notification received:', message)
        
        // Skip if message is invalid
        if (!message || typeof message !== 'object') {
          console.warn('Received invalid scraping_finished message - ignoring')
          return
        }
        
        // Create event to notify components that scraping has finished
        const scrapingFinishedEvent = new CustomEvent('scraping:finished', { 
          detail: message 
        })
        document.dispatchEvent(scrapingFinishedEvent)
        
        // Get album count from stats
        const albumsAdded = message.stats?.albums_added || 0
        const reviewsAdded = message.stats?.reviews_added || 0
        
        // Create notification message with album count
        let notificationMessage = ''
        
        if (albumsAdded > 0) {
          notificationMessage = `✅ Scraping complete: ${albumsAdded} new album${albumsAdded !== 1 ? 's' : ''} added`
          
          if (reviewsAdded > 0) {
            notificationMessage += ` and ${reviewsAdded} review${reviewsAdded !== 1 ? 's' : ''}`
          }
        } else {
          notificationMessage = `Scraping complete: No new albums found`
          
          if (reviewsAdded > 0) {
            notificationMessage += `, but ${reviewsAdded} new review${reviewsAdded !== 1 ? 's' : ''} added to existing albums`
          }
        }
        
        // Show notification about scraping completion
        notificationService.success(
          notificationMessage,
          {
            title: 'Scraping Finished',
            duration: 10000,
            dismissible: true
          }
        )
      })
    })
    
    onUnmounted(() => {
      console.log('App unmounting - cleaning up WebSocket and notifications')
      
      // Clean up listeners and connections
      if (notificationUnsubscribe) {
        notificationUnsubscribe()
      }
      
      if (newAlbumUnsubscribe) {
        newAlbumUnsubscribe()
      }
      
      // Stop ping interval
      websocketService.stopPingInterval()
      
      // Disconnect WebSocket
      websocketService.disconnect()
      
      // Clear any lingering notifications
      notificationService.clearAll()
    })

    return {
      currentYear,
      recentlyAddedAlbumId
    }
  }
}
</script>

<style>
/* Global styles */
:root {
  /* Typography */
  --font-sans: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif;
  --font-heading: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace;
  
  --line-height-body: 1.7;
  --line-height-heading: 1.3;
  
  /* Font sizing */
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 1rem;
  --text-md: 1.075rem;
  --text-lg: 1.125rem;
  --text-xl: 1.25rem;
  --text-2xl: 1.5rem;
  --text-3xl: 1.875rem;
  --text-4xl: 2.25rem;
  --text-5xl: 3rem;
  
  /* Other vars */
  --accent-color: #e63946;
  --accent-color-hover: #c32934;
  --text-color: rgba(255, 255, 255, 0.9);
  --text-muted: rgba(255, 255, 255, 0.7);
  --light-text: rgba(255, 255, 255, 0.7);
  --bg-color: #121212;
  --card-bg: #1e1e1e;
  --border-color: rgba(255, 255, 255, 0.1);
  --border-radius: 6px;
  --transition-time: 0.3s;
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: var(--font-sans);
  background-color: var(--bg-color);
  color: var(--text-color);
  line-height: var(--line-height-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-rendering: optimizeLegibility;
  font-feature-settings: "ss01", "ss02", "case", "cpsp", "cv01", "cv02", "cv03";
  letter-spacing: -0.011em;
}

h1, h2, h3, h4, h5, h6 {
  font-family: var(--font-heading);
  font-weight: 700;
  line-height: var(--line-height-heading);
  letter-spacing: -0.02em;
  margin-bottom: 1rem;
}

h1 {
  font-size: var(--text-4xl);
}

h2 {
  font-size: var(--text-3xl);
}

h3 {
  font-size: var(--text-2xl);
}

p {
  margin-bottom: 1.5rem;
}

a {
  color: var(--accent-color);
  text-decoration: none;
  transition: color var(--transition-time) ease;
}

a:hover {
  text-decoration: underline;
}

/* Basic layout */
.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

header {
  background-color: var(--card-bg);
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.logo h1 {
  font-family: var(--font-heading);
  font-size: var(--text-2xl);
  font-weight: 700;
  margin: 0;
  color: var(--text-color);
  letter-spacing: -0.02em;
}

nav {
  display: flex;
  gap: 1.5rem;
}

nav a {
  font-size: var(--text-md);
  color: var(--text-color);
  font-weight: 500;
  padding: 0.5rem 0;
  position: relative;
}

nav a:after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  width: 0;
  height: 2px;
  background-color: var(--accent-color);
  transition: width var(--transition-time) ease;
}

nav a:hover:after, 
nav a.router-link-active:after {
  width: 100%;
}

nav a.router-link-active {
  font-weight: 600;
}

main {
  flex: 1;
  padding: 2rem;
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
}

footer {
  background-color: var(--card-bg);
  padding: 1.5rem 2rem;
  text-align: center;
  font-size: var(--text-sm);
  color: var(--light-text);
}

/* Page transitions */
.page-enter-active,
.page-leave-active {
  transition: opacity 0.3s ease;
}

.page-enter-from,
.page-leave-to {
  opacity: 0;
}

@media (max-width: 768px) {
  header {
    flex-direction: column;
    padding: 1rem;
  }
  
  .logo {
    margin-bottom: 1rem;
  }
  
  nav {
    width: 100%;
    justify-content: center;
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

.notification .btn:active {
  transform: translateY(-2px);
}
</style> 