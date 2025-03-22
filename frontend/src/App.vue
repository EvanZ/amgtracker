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