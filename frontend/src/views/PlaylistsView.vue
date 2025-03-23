<template>
  <div class="playlists-view">
    <h1>Your Playlists</h1>
    
    <div v-if="loading" class="loading">
      <i class="fas fa-spinner fa-spin"></i> Loading playlists...
    </div>
    
    <div v-else-if="error" class="error">
      <p>{{ error }}</p>
      <button @click="loadPlaylists" class="btn btn-primary">Try Again</button>
    </div>
    
    <div v-else class="playlists-content">
      <!-- Playlists grid -->
      <div v-if="playlists && playlists.length > 0" class="playlists-section">
        <div class="playlist-grid">
          <div v-for="playlist in playlists" :key="playlist.id" class="playlist-card" @click="openPlaylistInAppleMusic(playlist)">
            <div class="playlist-artwork">
              <img v-if="getPlaylistArtwork(playlist)" :src="getPlaylistArtwork(playlist)" :alt="playlist.name" 
                  @error="handleImageError($event)" class="playlist-img">
              <div v-else class="placeholder-artwork">
                <i class="fas fa-music"></i>
                <span class="playlist-initial">{{ playlist.name ? playlist.name[0] : 'P' }}</span>
              </div>
            </div>
            <div class="playlist-info">
              <div class="playlist-name">{{ playlist.name }}</div>
              <div class="playlist-details">
                <div class="playlist-date" v-if="playlist.raw_data && playlist.raw_data.attributes && playlist.raw_data.attributes.lastModifiedDate">
                  Last updated: {{ new Date(playlist.raw_data.attributes.lastModifiedDate).toLocaleDateString() }}
                </div>
                <div class="playlist-tracks" v-if="playlist.tracks">
                  {{ playlist.tracks }} tracks
                </div>
              </div>
              <div class="playlist-link">
                <i class="fas fa-external-link-alt"></i> Open in Apple Music
              </div>
            </div>
            <div class="collapse-trigger" @click.stop="togglePlaylistData(playlist.id)">
              <span>Raw Data</span>
              <i class="fas" :class="expandedPlaylists.includes(playlist.id) ? 'fa-chevron-up' : 'fa-chevron-down'"></i>
            </div>
            <div v-if="expandedPlaylists.includes(playlist.id)" class="playlist-data">
              <pre>{{ JSON.stringify(playlist, null, 2) }}</pre>
            </div>
          </div>
        </div>
      </div>
      
      <div v-else class="no-playlists">
        <p>No playlists found in your Apple Music library.</p>
        <div class="connection-info" v-if="connectionInfo">
          <h3>Connection Status</h3>
          <div class="info-item">
            <span class="label">API Status:</span>
            <span class="value" :class="{'success': connectionInfo.status === 'success', 'error': connectionInfo.status === 'error', 'warning': connectionInfo.status === 'warning'}">
              {{ connectionInfo.status === 'success' ? 'Connected' : connectionInfo.status === 'warning' ? 'Connected with Issues' : 'Error' }}
            </span>
          </div>
          <div class="info-item">
            <span class="label">Message:</span>
            <span class="value">{{ connectionInfo.message }}</span>
          </div>
          <div v-if="connectionInfo.detailed_error" class="error-details">
            <h4>Error Details</h4>
            <pre>{{ connectionInfo.detailed_error }}</pre>
            
            <div class="auth-guidance" v-if="connectionInfo.detailed_error && connectionInfo.detailed_error.includes('401')">
              <h4>Authentication Issue Detected</h4>
              <p>A 401 Unauthorized error indicates your Apple Music authentication tokens need to be refreshed.</p>
              <div class="troubleshooting-steps">
                <h5>Troubleshooting Steps:</h5>
                <ol>
                  <li>Ensure your Apple Music subscription is active</li>
                  <li>Check that your developer token hasn't expired</li>
                  <li>Verify that you've authorized the app with the correct permissions</li>
                  <li>Contact the administrator to refresh the API tokens</li>
                </ol>
              </div>
            </div>
          </div>
          
          <div class="actions">
            <button @click="loadPlaylists" class="btn btn-primary">
              <i class="fas fa-sync-alt"></i> Retry Connection
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { appleMusicApi } from '../services/api'

export default {
  name: 'PlaylistsView',
  setup() {
    const playlists = ref([])
    const loading = ref(true)
    const error = ref(null)
    const expandedPlaylists = ref([])
    const connectionInfo = ref(null)
    
    const loadPlaylists = async () => {
      loading.value = true
      error.value = null
      
      try {
        // Use the testApi method which returns playlists directly
        const response = await appleMusicApi.testApi()
        connectionInfo.value = {
          status: response.status,
          message: response.message,
          detailed_error: response.detailed_error
        }
        
        if (response.status === 'success' && response.playlists && response.playlists.length > 0) {
          playlists.value = response.playlists
        } else {
          playlists.value = []
        }
      } catch (err) {
        error.value = 'Failed to load playlists. Please try again.'
        console.error('Error loading playlists:', err)
      } finally {
        loading.value = false
      }
    }
    
    const togglePlaylistData = (id) => {
      if (expandedPlaylists.value.includes(id)) {
        expandedPlaylists.value = expandedPlaylists.value.filter((i) => i !== id)
      } else {
        expandedPlaylists.value.push(id)
      }
    }
    
    const getPlaylistArtwork = (playlist) => {
      // Try to get artwork from raw data if available
      if (playlist.raw_data && 
          playlist.raw_data.attributes && 
          playlist.raw_data.attributes.artwork) {
        
        const artwork = playlist.raw_data.attributes.artwork
        
        // First check if there's a direct URL that doesn't need templating
        if (artwork.url && !artwork.url.includes('{w}') && !artwork.url.includes('{h}')) {
          return artwork.url
        }
        
        // Format the URL if we have width and height and URL template
        if (artwork.url && artwork.width && artwork.height) {
          // Replace {w} and {h} with actual values
          return artwork.url
            .replace('{w}', artwork.width)
            .replace('{h}', artwork.height)
        }
        
        // Try standard size if width/height not available
        if (artwork.url) {
          return artwork.url
            .replace('{w}', '600')
            .replace('{h}', '600')
        }
      }
      
      // Fallback: Check if there's a direct artwork URL at the playlist level
      if (playlist.artwork_url) {
        return playlist.artwork_url
      }
      
      // Fallback: Try to find artwork URL directly in the raw data
      if (playlist.raw_data && playlist.raw_data.attributes) {
        const attrs = playlist.raw_data.attributes
        
        // Check for artwork URL in different possible locations
        if (attrs.url) {
          return attrs.url
        }
      }
      
      return null
    }
    
    const handleImageError = (event) => {
      // Replace broken image with placeholder
      event.target.style.display = 'none'
      const container = event.target.parentNode
      
      // Create placeholder with initial
      const placeholder = document.createElement('div')
      placeholder.className = 'placeholder-artwork'
      
      // Add music icon
      const icon = document.createElement('i')
      icon.className = 'fas fa-music'
      placeholder.appendChild(icon)
      
      // Try to get playlist name from the card
      const nameElement = container.parentNode.querySelector('.playlist-name')
      let initial = 'P'
      if (nameElement && nameElement.textContent) {
        initial = nameElement.textContent.trim()[0]
      }
      
      // Add initial
      const initialSpan = document.createElement('span')
      initialSpan.className = 'playlist-initial'
      initialSpan.textContent = initial
      placeholder.appendChild(initialSpan)
      
      container.appendChild(placeholder)
    }
    
    const openPlaylistInAppleMusic = (playlist) => {
      // Try to extract URL from different possible locations
      let url = null
      let playlistId = null
      
      // First try to extract the playlist ID
      if (playlist.id) {
        playlistId = playlist.id
      } else if (playlist.raw_data?.id) {
        playlistId = playlist.raw_data.id
      }
      
      // If we have an ID, clean it and create a proper URL
      if (playlistId) {
        // Extract the actual ID part (p.XXXXXXXX) from any format
        const idMatch = playlistId.match(/p\.[a-zA-Z0-9]+/)
        if (idMatch) {
          playlistId = idMatch[0]
          url = `https://music.apple.com/library/playlist/${playlistId}`
        } else {
          // If not in p.XXX format, use the full ID
          url = `https://music.apple.com/library/playlist/${playlistId}`
        }
      }
      // If no ID, try extracting from URLs
      else {
        // Check raw_data attributes
        if (playlist.raw_data?.attributes?.url) {
          url = playlist.raw_data.attributes.url
        }
        // Check direct URL property
        else if (playlist.url) {
          url = playlist.url
        }
        // Check raw_data href
        else if (playlist.raw_data?.href) {
          url = playlist.raw_data.href
        }
        
        // Fix API URLs to user-facing URLs
        if (url) {
          // Convert API URL format to web format
          if (url.includes('/v1/me/library/playlists/')) {
            const idMatch = url.match(/playlists\/([^\/]+)/)
            if (idMatch && idMatch[1]) {
              url = `https://music.apple.com/library/playlist/${idMatch[1]}`
            }
          }
          // Fix plural 'playlists' to singular 'playlist'
          else if (url.includes('/library/playlists/')) {
            url = url.replace('/library/playlists/', '/library/playlist/')
          }
        }
      }
      
      if (url) {
        // Open in new tab
        window.open(url, '_blank')
      } else {
        console.error('No Apple Music URL found for playlist:', playlist.name)
        // Fallback to Apple Music homepage
        window.open('https://music.apple.com', '_blank')
      }
    }
    
    onMounted(() => {
      loadPlaylists()
    })
    
    return {
      playlists,
      loading,
      error,
      expandedPlaylists,
      connectionInfo,
      loadPlaylists,
      togglePlaylistData,
      getPlaylistArtwork,
      openPlaylistInAppleMusic,
      handleImageError
    }
  }
}
</script>

<style scoped>
h1 {
  font-family: 'Cinzel', serif;
  margin-bottom: 1.5rem;
  text-align: center;
}

.loading, .error {
  text-align: center;
  padding: 2rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
  margin-bottom: 2rem;
}

.loading i {
  margin-right: 0.5rem;
}

.error {
  color: var(--accent-color);
}

.error p {
  margin-bottom: 1rem;
}

.playlists-section {
  margin-bottom: 2rem;
}

.playlist-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 20px;
}

.playlist-card {
  display: flex;
  flex-direction: column;
  background-color: rgba(40, 40, 40, 0.5);
  border-radius: 8px;
  overflow: hidden;
  transition: transform 0.2s ease;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  cursor: pointer;
}

.playlist-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
}

.playlist-artwork {
  width: 100%;
  aspect-ratio: 1;
  background-color: #2c2c2c;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}

.playlist-artwork i {
  font-size: 48px;
  color: #888;
}

.playlist-artwork img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.playlist-card:hover .playlist-artwork img {
  transform: scale(1.05);
}

.placeholder-artwork {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #333333, #1a1a1a);
}

.playlist-initial {
  font-size: 54px;
  font-weight: bold;
  color: rgba(255, 255, 255, 0.2);
  margin-top: 8px;
}

.playlist-info {
  padding: 12px;
}

.playlist-name {
  font-weight: 600;
  margin-bottom: 5px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.playlist-details {
  font-size: 0.85rem;
  color: #aaa;
  margin-bottom: 8px;
}

.playlist-date, .playlist-tracks {
  margin-bottom: 3px;
}

.playlist-link {
  font-size: 0.85rem;
  color: var(--accent-color);
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 5px;
}

.collapse-trigger {
  padding: 8px 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background-color: rgba(0, 0, 0, 0.2);
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.collapse-trigger:hover {
  background-color: rgba(0, 0, 0, 0.3);
}

.collapse-trigger i {
  transition: transform 0.3s;
}

.playlist-data {
  padding: 1rem;
  background-color: rgba(0, 0, 0, 0.2);
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  overflow-x: auto;
}

.playlist-data pre {
  margin: 0;
  font-family: monospace;
  font-size: 0.85rem;
  color: #e0e0e0;
  white-space: pre-wrap;
}

.no-playlists {
  padding: 2rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
  text-align: center;
}

.connection-info {
  margin-top: 1.5rem;
  padding: 1.5rem;
  background-color: rgba(0, 0, 0, 0.2);
  border-radius: 8px;
  text-align: left;
}

.connection-info h3 {
  font-family: 'Cinzel', serif;
  margin-bottom: 1rem;
}

.info-item {
  display: flex;
  margin-bottom: 0.5rem;
}

.info-item .label {
  font-weight: bold;
  width: 100px;
}

.info-item .value {
  flex: 1;
}

.info-item .value.success {
  color: #00c853;
}

.info-item .value.error {
  color: var(--accent-color);
}

.error-details {
  margin-top: 1.5rem;
  padding: 1rem;
  background-color: rgba(194, 0, 0, 0.1);
  border: 1px solid rgba(194, 0, 0, 0.3);
  border-radius: 8px;
}

.error-details h4 {
  color: var(--accent-color);
  margin-bottom: 0.5rem;
}

.error-details pre {
  margin: 0;
  font-family: monospace;
  font-size: 0.85rem;
  color: #e0e0e0;
  white-space: pre-wrap;
}

.auth-guidance {
  margin-top: 1.5rem;
  padding: 1rem;
  background-color: rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  text-align: left;
}

.auth-guidance h4 {
  color: var(--accent-color);
  margin-bottom: 0.5rem;
}

.auth-guidance p {
  margin-bottom: 1rem;
}

.troubleshooting-steps {
  margin-top: 0.5rem;
  padding-left: 1rem;
}

.troubleshooting-steps h5 {
  color: var(--accent-color);
  margin-bottom: 0.5rem;
}

.troubleshooting-steps ol {
  margin: 0;
  padding: 0;
  list-style-type: decimal;
}

.troubleshooting-steps li {
  margin-bottom: 0.5rem;
}

.actions {
  margin-top: 1.5rem;
  text-align: center;
}

.actions button {
  padding: 0.75rem 1.5rem;
  background-color: var(--accent-color);
  color: var(--primary-color);
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: bold;
  cursor: pointer;
  transition: background-color 0.3s;
}

.actions button:hover {
  background-color: var(--accent-color-hover);
  transform: translateY(-2px);
}
</style> 