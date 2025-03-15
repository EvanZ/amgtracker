<template>
  <div class="apple-music-view">
    <h1>Apple Music Integration</h1>
    
    <div v-if="loading" class="loading">
      <i class="fas fa-spinner fa-spin"></i> Loading Apple Music status...
    </div>
    
    <div v-else-if="error" class="error">
      <p>{{ error }}</p>
      <button @click="checkStatus" class="btn btn-primary">Try Again</button>
    </div>
    
    <div v-else class="apple-music-content">
      <div class="status-card" :class="{ 'status-configured': status.configured, 'status-not-configured': !status.configured }">
        <div class="status-icon">
          <i :class="status.configured ? 'fas fa-check-circle' : 'fas fa-exclamation-circle'"></i>
        </div>
        <div class="status-info">
          <h2>{{ status.configured ? 'Connected' : 'Not Connected' }}</h2>
          <p>{{ status.message }}</p>
        </div>
      </div>
      
      <div v-if="!status.configured" class="setup-instructions">
        <h3>How to Set Up Apple Music Integration</h3>
        <ol>
          <li>
            <strong>Create an Apple Developer Account</strong>
            <p>If you don't already have one, sign up at <a href="https://developer.apple.com" target="_blank">developer.apple.com</a>.</p>
          </li>
          <li>
            <strong>Create a MusicKit Key</strong>
            <p>In the Apple Developer portal, go to Certificates, Identifiers & Profiles, and create a new MusicKit Key.</p>
          </li>
          <li>
            <strong>Download the Private Key</strong>
            <p>Download the private key file (.p8) and keep it secure.</p>
          </li>
          <li>
            <strong>Get Your Team ID and Key ID</strong>
            <p>Note your Team ID from your account information and the Key ID from the MusicKit key you created.</p>
          </li>
          <li>
            <strong>Get a User Token</strong>
            <p>You'll need to implement MusicKit JS to get a user token, or use a tool to generate one.</p>
          </li>
          <li>
            <strong>Update Your .env File</strong>
            <p>Add the following to your .env file:</p>
            <pre>
APPLE_MUSIC_TEAM_ID=your_team_id
APPLE_MUSIC_KEY_ID=your_key_id
APPLE_MUSIC_PRIVATE_KEY=path_to_private_key_file
APPLE_MUSIC_USER_TOKEN=your_user_token
            </pre>
          </li>
          <li>
            <strong>Restart the Backend</strong>
            <p>Restart your backend server for the changes to take effect.</p>
          </li>
        </ol>
      </div>
      
      <div v-if="status.configured && playlists.length > 0" class="playlists-section">
        <h3>Your Metal Playlists</h3>
        <div class="playlists-grid">
          <div v-for="playlist in playlists" :key="playlist.id" class="playlist-card">
            <div class="playlist-year">{{ playlist.year }}</div>
            <h4 class="playlist-name">{{ playlist.playlist_name }}</h4>
            <div class="playlist-count">{{ playlist.album_count }} albums</div>
            <div class="playlist-date">Created: {{ formatDate(playlist.created_at) }}</div>
          </div>
        </div>
      </div>
      
      <div v-else-if="status.configured && playlists.length === 0" class="no-playlists">
        <p>No playlists have been created yet. Playlists will be automatically created when you scrape new albums.</p>
        <router-link to="/" class="btn btn-primary">
          <i class="fas fa-sync-alt"></i> Scrape New Albums
        </router-link>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { appleMusicApi } from '../services/api'
import { format } from 'date-fns'

export default {
  name: 'AppleMusicView',
  setup() {
    const status = ref({ configured: false, message: '' })
    const playlists = ref([])
    const loading = ref(true)
    const error = ref(null)
    
    const checkStatus = async () => {
      loading.value = true
      error.value = null
      
      try {
        const response = await appleMusicApi.getStatus()
        status.value = response
        
        if (response.configured) {
          await fetchPlaylists()
        }
      } catch (err) {
        error.value = 'Failed to check Apple Music status. Please try again.'
        console.error('Error checking Apple Music status:', err)
      } finally {
        loading.value = false
      }
    }
    
    const fetchPlaylists = async () => {
      try {
        const response = await appleMusicApi.getPlaylists()
        playlists.value = response
      } catch (err) {
        console.error('Error fetching playlists:', err)
      }
    }
    
    const formatDate = (dateString) => {
      try {
        const date = new Date(dateString)
        return format(date, 'MMMM d, yyyy')
      } catch (e) {
        return dateString
      }
    }
    
    onMounted(() => {
      checkStatus()
    })
    
    return {
      status,
      playlists,
      loading,
      error,
      checkStatus,
      formatDate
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

.status-card {
  display: flex;
  align-items: center;
  padding: 2rem;
  border-radius: 8px;
  margin-bottom: 2rem;
}

.status-configured {
  background-color: rgba(0, 128, 0, 0.2);
  border: 1px solid rgba(0, 128, 0, 0.5);
}

.status-not-configured {
  background-color: rgba(194, 0, 0, 0.2);
  border: 1px solid rgba(194, 0, 0, 0.5);
}

.status-icon {
  font-size: 3rem;
  margin-right: 1.5rem;
}

.status-configured .status-icon {
  color: #00c853;
}

.status-not-configured .status-icon {
  color: var(--accent-color);
}

.status-info h2 {
  margin-bottom: 0.5rem;
  font-family: 'Cinzel', serif;
}

.setup-instructions {
  background-color: var(--secondary-color);
  padding: 2rem;
  border-radius: 8px;
  margin-bottom: 2rem;
}

.setup-instructions h3 {
  font-family: 'Cinzel', serif;
  margin-bottom: 1.5rem;
  text-align: center;
}

.setup-instructions ol {
  padding-left: 1.5rem;
}

.setup-instructions li {
  margin-bottom: 1.5rem;
}

.setup-instructions strong {
  display: block;
  margin-bottom: 0.5rem;
  color: var(--accent-color);
}

.setup-instructions pre {
  background-color: #222;
  padding: 1rem;
  border-radius: 4px;
  overflow-x: auto;
  margin-top: 0.5rem;
  font-family: monospace;
}

.playlists-section h3 {
  font-family: 'Cinzel', serif;
  margin-bottom: 1.5rem;
  text-align: center;
}

.playlists-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 1.5rem;
}

.playlist-card {
  background-color: var(--secondary-color);
  padding: 1.5rem;
  border-radius: 8px;
  transition: transform 0.3s, box-shadow 0.3s;
}

.playlist-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 6px 12px rgba(0, 0, 0, 0.3);
}

.playlist-year {
  font-size: 2rem;
  font-weight: 700;
  color: var(--accent-color);
  margin-bottom: 0.5rem;
}

.playlist-name {
  font-family: 'Cinzel', serif;
  margin-bottom: 1rem;
}

.playlist-count, .playlist-date {
  font-size: 0.9rem;
  color: var(--light-text);
}

.no-playlists {
  text-align: center;
  padding: 2rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
}

.no-playlists p {
  margin-bottom: 1.5rem;
}

@media (max-width: 768px) {
  .status-card {
    flex-direction: column;
    text-align: center;
  }
  
  .status-icon {
    margin-right: 0;
    margin-bottom: 1rem;
  }
}
</style> 