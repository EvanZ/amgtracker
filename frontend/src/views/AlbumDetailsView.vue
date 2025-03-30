<template>
  <div class="album-details">
    <div v-if="loading" class="loading">
      <i class="fas fa-spinner fa-spin"></i> Loading album details...
    </div>
    
    <div v-else-if="error" class="error">
      <p>{{ error }}</p>
      <router-link to="/" class="btn btn-secondary">
        <i class="fas fa-arrow-left"></i> Back to Home
      </router-link>
    </div>
    
    <div v-else-if="!album" class="not-found">
      <h2>Album Not Found</h2>
      <p>The album you're looking for doesn't exist or has been removed.</p>
      <router-link to="/" class="btn btn-secondary">
        <i class="fas fa-arrow-left"></i> Back to Home
      </router-link>
    </div>
    
    <div v-else class="album-content">
      <div class="album-header">
        <router-link to="/" class="back-link">
          <i class="fas fa-arrow-left"></i> Back to Home
        </router-link>
      </div>
      
      <div class="album-grid">
        <div class="album-cover-section">
          <div class="album-cover-container">
            <img :src="album.album_art_url || '/placeholder-album.jpg'" :alt="album.album_name" class="album-cover">
            <div v-if="averageRating" class="album-rating">{{ averageRating }}</div>
          </div>
          
          <div class="album-meta">
            <div v-if="mostRecentReviewDate" class="meta-item">
              <i class="fas fa-calendar-alt"></i>
              <span>Review date: {{ formatDate(mostRecentReviewDate) }}</span>
            </div>
            
            <div v-if="album.release_date" class="meta-item">
              <i class="fas fa-calendar"></i>
              <span>Release date: {{ formatDate(album.release_date) }}</span>
            </div>
            
            <div v-if="album.genre" class="meta-item">
              <i class="fas fa-tag"></i>
              <span>{{ album.genre }}</span>
            </div>
            
            <div v-if="album.apple_music_url" class="meta-item">
              <a :href="album.apple_music_url" target="_blank" class="apple-music-link">
                <i class="fab fa-apple"></i> Listen on Apple Music
              </a>
            </div>
          </div>
        </div>
        
        <div class="album-info">
          <h1 class="album-title">{{ album.album_name }}</h1>
          <h2 class="band-name">{{ album.band_name }}</h2>
          
          
          <!-- Apple Music Embed Section -->
          <div v-if="album.apple_music_id" class="apple-music-embed">
            <h3>Preview on Apple Music</h3>
            
            <!-- Direct iframe rendering approach -->
            <div class="embed-container" ref="embedContainer"></div>
            
            <!-- Add to Playlist Section -->
            <div class="playlist-section">
              <h4>Add to Playlist</h4>
              <div class="playlist-controls">
                <select 
                  v-model="selectedPlaylistId" 
                  class="playlist-select"
                  :disabled="isAddingToPlaylist"
                >
                  <option value="">Select a playlist</option>
                  <option 
                    v-for="playlist in playlists" 
                    :key="playlist.id" 
                    :value="playlist.id"
                  >
                    {{ playlist.name }} ({{ playlist.track_count }} tracks)
                  </option>
                </select>
                <button 
                  @click="handleAddToPlaylist"
                  class="add-to-playlist-btn"
                  :disabled="!selectedPlaylistId || isAddingToPlaylist"
                >
                  {{ isAddingToPlaylist ? 'Adding...' : 'Add to Playlist' }}
                </button>
              </div>
              <p v-if="playlistSuccess" class="success-message">{{ playlistSuccess }}</p>
              <p v-if="playlistError" class="error-message">{{ playlistError }}</p>
            </div>
          </div>
          
          <!-- YouTube Video Section -->
          <div v-if="youtubeEmbedUrl" class="youtube-embed">
            <h3>Watch on YouTube</h3>
            <div class="video-container">
              <iframe 
                :src="youtubeEmbedUrl"
                frameborder="0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowfullscreen>
              </iframe>
            </div>
          </div>
          
          <div v-if="reviews && reviews.length > 0" class="reviews">
            <h3>Review</h3>
            
            <div v-for="review in reviews" :key="review.id" class="review">
              <div class="review-header">
                <h4>By {{ getAuthorName(review) }}</h4>
                <div v-if="review.rating" class="review-rating">
                  {{ review.rating }}
                </div>  
              </div>              
              
              <div v-if="review.review_date" class="review-date">
                {{ formatDate(review.review_date) }}
              </div>
              
              <p v-if="review.review_text" class="review-text">
                {{ review.review_text }}
              </p>
              <p v-else class="review-text-empty">
                No review text available.
                <span v-if="review.review_url">Please check the full review for details.</span>
              </p>
              
              <a v-if="review.review_url" :href="review.review_url" target="_blank" class="review-link">
                Read full review <i class="fas fa-external-link-alt"></i>
              </a>
            </div>
          </div>
          <div v-if="songs && songs.length > 0" class="tracklist">
            <h3>Tracklist</h3>
            <ol>
              <li v-for="song in songs" :key="song.id">
                <div class="song-info">
                  <span class="track-number">{{ song.track_number || '--' }}. </span>
                  <span class="song-title">{{ song.title }}</span>
                </div>
                <span v-if="song.duration" class="song-duration">{{ formatDuration(song.duration) }}</span>
              </li>
            </ol>
          </div>

        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAlbumsStore } from '../store/albums'
import { storeToRefs } from 'pinia'
import { format } from 'date-fns'
import { getYoutubeEmbedUrl } from '../utils/youtube'
import { getPlaylists, addAlbumToPlaylist } from '../utils/appleMusic'

export default {
  name: 'AlbumDetailsView',
  setup() {
    const route = useRoute()
    const albumsStore = useAlbumsStore()
    const { currentAlbum, loading, error } = storeToRefs(albumsStore)
    
    // Enable debug mode for troubleshooting
    const DEBUG = ref(true)
    
    // Manual Apple Music ID input state
    const manualAppleMusicId = ref('')
    const manualPreviewAvailable = ref(false)
    const manualEmbedCode = ref('')
    
    const album = computed(() => currentAlbum.value)
    const songs = computed(() => currentAlbum.value?.songs || [])
    const reviews = computed(() => currentAlbum.value?.reviews || [])
    
    // YouTube video embed URL
    const youtubeEmbedUrl = ref(null)
    
    // Playlist functionality
    const playlists = ref([])
    const selectedPlaylistId = ref('')
    const isAddingToPlaylist = ref(false)
    const playlistError = ref('')
    const playlistSuccess = ref('')
    
    // Function to fetch YouTube video
    const fetchYoutubeVideo = async () => {
      if (!album.value?.band_name || !album.value?.album_name) return
      
      try {
        const embedUrl = await getYoutubeEmbedUrl(album.value.band_name, album.value.album_name)
        youtubeEmbedUrl.value = embedUrl
      } catch (error) {
        console.error('Error fetching YouTube video:', error)
      }
    }
    
    // Watch for album changes to fetch YouTube video
    watch(() => album.value, (newValue) => {
      if (newValue) {
        fetchYoutubeVideo()
      }
    }, { immediate: true })
    
    const reviewSources = computed(() => {
      return [...new Set(reviews.value.map(review => review.source))]
    })
    
    const averageRating = computed(() => {
      if (!reviews.value || reviews.value.length === 0) return null
      const ratings = reviews.value
        .filter(review => review.rating !== null && review.rating !== undefined)
        .map(review => review.rating)
      
      if (ratings.length === 0) return 'N/A'
      const avg = ratings.reduce((sum, rating) => sum + rating, 0) / ratings.length
      return avg.toFixed(1)
    })
    
    const mostRecentReviewDate = computed(() => {
      if (!reviews.value || reviews.value.length === 0) return null
      
      // Filter reviews with valid dates
      const reviewsWithDates = reviews.value
        .filter(review => review.review_date)
        .map(review => ({
          ...review,
          date: new Date(review.review_date)
        }))
      
      if (reviewsWithDates.length === 0) return null
      
      // Sort by date descending and get the most recent one
      reviewsWithDates.sort((a, b) => b.date - a.date)
      return reviewsWithDates[0].review_date
    })
    
    const formatDate = (dateString) => {
      try {
        const date = new Date(dateString)
        return format(date, 'MMMM d, yyyy')
      } catch (e) {
        return dateString
      }
    }
    
    const formatDuration = (milliseconds) => {
      if (!milliseconds) return ''
      // Convert milliseconds to seconds first
      const totalSeconds = Math.floor(milliseconds / 1000)
      const minutes = Math.floor(totalSeconds / 60)
      const remainingSeconds = totalSeconds % 60
      return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`
    }
    
    const getAuthorName = (review) => {
      if (!review || !review.author) return 'Unknown author';
      
      // If author is a string, return it directly
      if (typeof review.author === 'string') return review.author;
      
      // If author is an object, try to find a name property
      if (typeof review.author === 'object') {
        console.log('Author is an object:', review.author);
        // Try common properties that might contain the name
        if (review.author.name) return review.author.name;
        if (review.author.full_name) return review.author.full_name;
        
        // Try to stringify it if nothing else works
        try {
          return JSON.stringify(review.author);
        } catch (e) {
          return 'Complex author object';
        }
      }
      
      return 'Unknown author';
    };
    
    const formatRating = (rating) => {
      if (!rating) return 'N/A'
      return rating.toFixed(1)
    }
    
    const sanitizeEmbed = (html) => {
      // Basic sanitization - in a production app, use a proper sanitization library
      if (!html) return ''
      return html
    }
    
    const generateEmbedCode = (albumId) => {
      if (!albumId) return ''
      
      return `<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" 
              frameborder="0" 
              height="450" 
              style="width:100%;max-width:660px;overflow:hidden;border-radius:10px;" 
              sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" 
              src="https://embed.music.apple.com/us/album/${albumId}?app=music&amp;showPlaylistButton=true"></iframe>`
    }
    
    const sanitizedEmbedCode = computed(() => {
      if (!album.value) {
        console.log('No album data available')
        return ''
      }
      
      // First try to use the album's embed_code if available
      if (album.value.embed_code) {
        console.log(`Using original embed code for album ${album.value.id}`)
        return album.value.embed_code
      }
      
      // Then try to use the album's apple_music_id if available
      if (album.value.apple_music_id) {
        console.log(`Using Apple Music ID for album ${album.value.id}: ${album.value.apple_music_id}`)
        console.log(`Generating new embed code for album ${album.value.id}`)
        return generateEmbedCode(album.value.apple_music_id)
      }
      
      console.log('No Apple Music ID or embed code available for this album')
      return ''
    })
    
    const manualEmbedContainer = ref(null)
    
    const setManualAppleMusicId = () => {
      if (!manualAppleMusicId.value) {
        alert('Please enter an Apple Music ID')
        return
      }
      
      console.log('Manual Apple Music ID set:', manualAppleMusicId.value)
      manualPreviewAvailable.value = true
      
      // Wait for the DOM to update and show the container
      setTimeout(() => {
        if (!manualEmbedContainer.value) {
          console.error('Manual embed container not found in DOM')
          return
        }
        
        // Clear existing content
        manualEmbedContainer.value.innerHTML = ''
        
        // Create iframe element directly
        const iframe = document.createElement('iframe')
        iframe.allow = "autoplay *; encrypted-media *; fullscreen *; clipboard-write"
        iframe.frameBorder = "0"
        iframe.height = "450"
        iframe.style.width = "100%"
        iframe.style.maxWidth = "660px"
        iframe.style.overflow = "hidden"
        iframe.style.borderRadius = "10px"
        iframe.sandbox = "allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation"
        iframe.src = `https://embed.music.apple.com/us/album/${manualAppleMusicId.value}`
        
        // Log for debugging
        console.log('Inserting manual iframe with src:', iframe.src)
        
        // Append to container
        manualEmbedContainer.value.appendChild(iframe)
      }, 100)
    }
    
    // New method to directly insert the iframe into the DOM
    const embedContainer = ref(null)
    
    const insertEmbed = () => {
      if (!embedContainer.value || !album.value?.apple_music_id) {
        console.log('Cannot insert embed: container or Apple Music ID missing')
        return
      }
      
      // Clear existing content
      embedContainer.value.innerHTML = ''
      
      // Create iframe element directly
      const iframe = document.createElement('iframe')
      iframe.allow = "autoplay *; encrypted-media *; fullscreen *; clipboard-write"
      iframe.frameBorder = "0"
      iframe.height = "450"
      iframe.style.width = "100%"
      iframe.style.maxWidth = "660px"
      iframe.style.overflow = "hidden"
      iframe.style.borderRadius = "10px"
      iframe.sandbox = "allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation"
      iframe.src = `https://embed.music.apple.com/us/album/${album.value.apple_music_id}`
      
      // Log for debugging
      console.log('Inserting iframe with src:', iframe.src)
      
      // Append to container
      embedContainer.value.appendChild(iframe)
      
      return true
    }
    
    const reinsertEmbed = () => {
      console.log('Reinserting embed...')
      insertEmbed()
    }
    
    const fetchAlbumDetails = () => {
      const albumId = parseInt(route.params.id)
      if (!isNaN(albumId)) {
        albumsStore.fetchAlbumDetails(albumId)
      }
    }
    
    const fetchPlaylists = async () => {
      if (!album.value?.apple_music_id) return
      
      try {
        playlists.value = await getPlaylists()
      } catch (error) {
        console.error('Error fetching playlists:', error)
        playlistError.value = 'Failed to load playlists'
      }
    }
    
    const handleAddToPlaylist = async () => {
      if (!selectedPlaylistId.value || !album.value?.apple_music_id) {
        playlistError.value = 'Please select a playlist and ensure the album has an Apple Music ID'
        return
      }
      
      isAddingToPlaylist.value = true
      playlistError.value = ''
      playlistSuccess.value = ''
      
      try {
        const response = await addAlbumToPlaylist(selectedPlaylistId.value, album.value.apple_music_id)
        
        if (response.success) {
          playlistSuccess.value = 'Album added to playlist successfully!'
          selectedPlaylistId.value = '' // Reset selection
          
          // Refresh playlist list to update track counts
          setTimeout(() => {
            fetchPlaylists()
          }, 1000)
        } else {
          playlistError.value = response.message || 'Failed to add album to playlist'
        }
      } catch (error) {
        console.error('Error adding album to playlist:', error)
        playlistError.value = 'An error occurred while adding to playlist'
      } finally {
        isAddingToPlaylist.value = false
      }
    }
    
    onMounted(() => {
      fetchAlbumDetails()
      
      // Debug album data structure
      setTimeout(() => {
        if (currentAlbum.value) {
          console.log('COMPLETE RAW ALBUM DATA:')
          console.log(JSON.stringify(currentAlbum.value, null, 2))
          
          console.log('Detail view - Album:', currentAlbum.value)
          console.log('Detail view - Album ID:', currentAlbum.value.id)
          console.log('Detail view - Album name:', currentAlbum.value.band_name, '-', currentAlbum.value.album_name)
          console.log('Detail view - Album Apple Music ID:', currentAlbum.value.apple_music_id)
          console.log('Detail view - Album embed code exists:', !!currentAlbum.value.embed_code)
          
          // Specific check for Nite album (ID 2252)
          if (currentAlbum.value.id === 2252) {
            console.log('NITE ALBUM DETECTED - Debugging info:')
            console.log('  Apple Music ID:', currentAlbum.value.apple_music_id)
            console.log('  Apple Music URL:', currentAlbum.value.apple_music_url)
            console.log('  Embed code exists:', !!currentAlbum.value.embed_code)
            if (currentAlbum.value.embed_code) {
              console.log('  Embed code length:', currentAlbum.value.embed_code.length)
              console.log('  Embed code preview:', currentAlbum.value.embed_code.substring(0, 100) + '...')
            }
          }
          
          console.log('Detail view - Album genre:', currentAlbum.value.genre)
          console.log('Detail view - Reviews:', currentAlbum.value.reviews)
          if (currentAlbum.value.reviews?.length > 0) {
            console.log('Detail view - First review author:', currentAlbum.value.reviews[0].author)
          }
          
          // Attempt to insert the embed iframe after data is loaded
          console.log('Attempting to insert Apple Music embed directly...')
          setTimeout(() => {
            insertEmbed()
          }, 500)
        }
      }, 1000)
    })
    
    watch(() => route.params.id, () => {
      fetchAlbumDetails()
    })
    
    // Watch for album data changes to insert the embed
    watch(() => album.value, (newValue) => {
      if (newValue && newValue.apple_music_id) {
        console.log('Album data changed, reinserting embed...')
        setTimeout(() => {
          insertEmbed()
        }, 500)
      }
      
      // DEEP DEBUG: Let's see exactly what's coming from the API
      console.log('=================== DEEP DEBUG ===================')
      console.log('Album data changed. Raw album value:')
      console.log(JSON.stringify(newValue, null, 2))
      console.log('Checking key properties:')
      if (newValue) {
        console.log(`ID: ${newValue.id}`)
        console.log(`Name: ${newValue.band_name} - ${newValue.album_name}`)
        console.log(`Has apple_music_id property: ${Object.prototype.hasOwnProperty.call(newValue, 'apple_music_id')}`)
        console.log(`apple_music_id: ${newValue.apple_music_id}`)
        console.log(`apple_music_id type: ${typeof newValue.apple_music_id}`)
        console.log(`Has embed_code property: ${Object.prototype.hasOwnProperty.call(newValue, 'embed_code')}`)
        console.log(`embed_code: ${newValue.embed_code ? 'Present' : 'Not present'}`)
        
        // Check if the object structure has nested properties we're not accessing properly
        const keys = Object.keys(newValue)
        console.log('All keys in album object:')
        console.log(keys)
        
        // Check if any property contains Apple Music ID
        keys.forEach(key => {
          const value = newValue[key]
          if (typeof value === 'string' && value.includes('music.apple.com')) {
            console.log(`Found Apple Music URL in property ${key}: ${value}`)
          }
          if (typeof value === 'string' && /^\d{10}$/.test(value)) {
            console.log(`Found potential Apple Music ID in property ${key}: ${value}`)
          }
        })
      }
      console.log('=================== END DEBUG ===================')
    }, { deep: true })
    
    // Load playlists when album data is available
    watch(() => album.value, (newValue) => {
      if (newValue?.apple_music_id) {
        fetchPlaylists()
      }
    }, { immediate: true })
    
    return {
      album,
      songs,
      reviews,
      reviewSources,
      loading,
      error,
      averageRating,
      mostRecentReviewDate,
      formatDate,
      formatDuration,
      getAuthorName,
      formatRating,
      sanitizeEmbed,
      generateEmbedCode,
      sanitizedEmbedCode,
      manualAppleMusicId,
      manualPreviewAvailable,
      manualEmbedCode,
      manualEmbedContainer,
      setManualAppleMusicId,
      embedContainer,
      insertEmbed,
      reinsertEmbed,
      youtubeEmbedUrl,
      playlists,
      selectedPlaylistId,
      isAddingToPlaylist,
      playlistError,
      playlistSuccess,
      handleAddToPlaylist
    }
  }
}
</script>

<style scoped>
.loading, .error, .not-found {
  text-align: center;
  padding: 2rem;
  background-color: var(--secondary-color, rgba(0, 0, 0, 0.2));
  border-radius: 8px;
  margin-bottom: 2rem;
}

.loading i {
  margin-right: 0.5rem;
}

.error {
  color: var(--accent-color);
}

.error p, .not-found p {
  margin-bottom: 1rem;
}

.album-header {
  margin-bottom: 2rem;
}

.back-link {
  display: inline-flex;
  align-items: center;
  color: var(--text-color);
  text-decoration: none;
  font-weight: 500;
}

.back-link i {
  margin-right: 0.5rem;
}

.back-link:hover {
  color: var(--accent-color);
}

.album-title {
  font-family: var(--font-heading);
  font-size: 2.5rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.band-name {
  font-family: var(--font-heading);
  font-size: 1.75rem;
  font-weight: 600;
  margin-bottom: 1.5rem;
  color: var(--light-text);
  letter-spacing: -0.01em;
}

.album-meta {
  margin-top: 1.25rem;
}

.meta-item {
  margin-bottom: 1rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.95rem;
  color: var(--light-text);
}

.apple-music-link {
  display: inline-flex;
  align-items: center;
  color: white;
  text-decoration: none;
  padding: 0.5rem 1rem;
  background-color: var(--accent-color);
  border-radius: 4px;
  margin-top: 0.5rem;
}

.apple-music-link i {
  color: white;
  margin-right: 0.5rem;
}

.apple-music-link:hover {
  background-color: #990000; /* Darker red on hover */
}

.tracklist {
  margin-top: 2rem;
}

.tracklist h3, .reviews h3, .apple-music-embed h3 {
  font-family: var(--font-heading);
  font-size: 1.5rem;
  font-weight: 600;
  margin: 2rem 0 1.5rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--border-color);
  letter-spacing: -0.01em;
}

.tracklist ol {
  list-style-position: inside;
  padding-left: 0;
}

.tracklist li {
  padding: 0.6rem 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 1rem;
}

.song-info {
  display: flex;
  align-items: center;
}

.track-number {
  font-weight: 500;
  margin-right: 0.5rem;
  opacity: 0.8;
  min-width: 2.5rem;
}

.song-title {
  font-weight: normal;
}

.song-duration {
  font-size: 0.85rem;
  color: var(--light-text);
  font-family: monospace;
}

.reviews {
  margin-top: 2rem;
  padding: 1.5rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
}

.reviews-summary {
  margin-bottom: 1.5rem;
  padding: 1rem;
  background-color: rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
}

.avg-rating, .review-sources {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.reviews-summary .label {
  font-weight: bold;
  color: var(--accent-color);
}

.review {
  background: rgba(0, 0, 0, 0.4);
  padding: 1.25rem;
  border-radius: var(--border-radius);
  margin-bottom: 2rem;
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.2);
}

.light-theme .review {
  background: var(--review-bg, rgba(240, 240, 240, 0.8));
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
  border: 1px solid rgba(0, 0, 0, 0.1);
}

.review-text {
  font-family: var(--font-serif);
  font-size: 1.25rem;
  line-height: 1.7;
  letter-spacing: 0.01em;
  margin: 1.5rem 0;
  color: var(--review-text-color, rgba(255, 255, 255, 0.95));
}

.light-theme .review-text {
  color: var(--review-text-color-light, rgba(0, 0, 0, 0.85));
}

.review-date {
  font-size: 0.9rem;
  color: var(--light-text);
  margin-bottom: 0.5rem;
  display: block;
}

.light-theme .review-date {
  color: rgba(0, 0, 0, 0.7);
  font-weight: 500;
}

.meta-item {
  display: flex;
  align-items: center;
  margin-bottom: 0.5rem;
  font-size: 0.95rem;
  color: var(--light-text);
}

.light-theme .meta-item {
  color: rgba(0, 0, 0, 0.7);
}

.song-duration {
  color: var(--light-text);
}

.light-theme .song-duration {
  color: rgba(0, 0, 0, 0.65);
}

.meta-label {
  font-weight: 500;
  margin-right: 0.5rem;
  min-width: 100px;
  color: var(--light-text);
}

.light-theme .meta-label {
  color: rgba(0, 0, 0, 0.7);
}

.track-number {
  color: var(--light-text);
  margin-right: 0.75rem;
  width: 30px;
  text-align: right;
}

.light-theme .track-number {
  color: rgba(0, 0, 0, 0.6);
}

.track-title {
  font-weight: 500;
  margin-right: 0.5rem;
  flex-grow: 1;
}

.light-theme .track-title {
  color: rgba(0, 0, 0, 0.9);
}

.album-title {
  font-family: var(--font-heading);
  font-size: 2.5rem;
  font-weight: 700;
  margin-bottom: 0.75rem;
  line-height: 1.2;
  color: var(--text-color);
}

.light-theme .album-title {
  color: rgba(0, 0, 0, 0.9);
}

.band-name {
  font-size: 1.75rem;
  margin-bottom: 1rem;
  color: var(--light-text);
}

.light-theme .band-name {
  color: rgba(0, 0, 0, 0.8);
}

.album-metadata, .tracklist-header {
  margin: 2rem 0 1rem;
  padding-bottom: 0.5rem;
  font-weight: 600;
  border-bottom: 1px solid var(--border-color);
  color: var(--text-color);
}

.light-theme .album-metadata, 
.light-theme .tracklist-header {
  color: rgba(0, 0, 0, 0.9);
  border-bottom: 1px solid rgba(0, 0, 0, 0.1);
}

.play-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.5rem 1rem;
  background-color: var(--accent-color);
  color: white;
  border-radius: var(--border-radius);
  font-weight: 600;
  border: none;
  cursor: pointer;
  transition: background-color 0.2s;
  margin-top: 1rem;
}

.play-button:hover {
  background-color: var(--accent-color-hover, #d32f2f);
}

.light-theme .card {
  background-color: white;
  border: 1px solid rgba(0, 0, 0, 0.1);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.light-theme .back-button {
  background-color: rgba(0, 0, 0, 0.05);
  color: rgba(0, 0, 0, 0.7);
}

.light-theme .back-button:hover {
  background-color: rgba(0, 0, 0, 0.1);
}

.light-theme .rating-badge {
  background-color: var(--accent-color);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.light-theme .error-message {
  background-color: rgba(255, 0, 0, 0.1);
  color: #d32f2f;
  border: 1px solid rgba(211, 47, 47, 0.3);
}

.genres-container {
  display: flex;
  align-items: flex-start;
}

.genre-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-left: 0.5rem;
}

.genre-tag {
  background-color: #2a2a2a;
  color: #ddd;
  font-size: 0.8rem;
  padding: 3px 8px;
  border-radius: 4px;
  display: inline-block;
}

.missing-info {
  color: #999;
  font-style: italic;
}

.apple-music-embed {
  margin-top: 2rem;
  padding: 1.5rem;
  background-color: rgba(0, 0, 0, 0.4);
  border-radius: 8px;
  border-left: 4px solid #fa586a;
}

.embed-container {
  width: 100%;
  margin: 1rem 0;
}

.debug-info {
  margin-top: 1.5rem;
  padding: 1rem;
  background-color: rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  font-family: monospace;
  font-size: 0.9rem;
  color: #999;
}

.manual-input {
  margin-top: 1.5rem;
  padding: 1.5rem;
  background-color: rgba(255, 255, 255, 0.05);
  border-radius: 6px;
  border-left: 4px solid #2a6496;
}

.manual-input h4 {
  margin-top: 0;
  margin-bottom: 0.8rem;
  color: #2a6496;
}

.input-group {
  display: flex;
  gap: 0.5rem;
  margin: 1rem 0;
}

.form-input {
  flex: 1;
  padding: 0.5rem;
  border: 1px solid var(--border-color);
  border-radius: 4px;
  background-color: var(--bg-color);
  color: var(--text-color);
}

.btn-primary {
  padding: 0.5rem 1rem;
  background-color: #2a6496;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.btn-primary:hover {
  background-color: #1d4b72;
}

.manual-preview {
  margin-top: 1.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-color);
}

.fallback-embed {
  margin-top: 1.5rem;
  padding: 1rem;
  background-color: rgba(255, 255, 255, 0.05);
  border-radius: 6px;
  text-align: center;
  border-left: 4px solid #fa586a;
}

.fallback-embed p {
  margin-bottom: 1rem;
  font-style: italic;
  color: #aaa;
}

.fallback-embed .apple-music-link {
  display: inline-flex;
  align-items: center;
  background-color: var(--accent-color);
  color: white;
  padding: 0.7rem 1.2rem;
  border-radius: 4px;
  text-decoration: none;
  font-weight: 500;
  transition: background-color 0.2s;
}

.fallback-embed .apple-music-link i {
  margin-right: 0.5rem;
  font-size: 1.2rem;
}

.fallback-embed .apple-music-link:hover {
  background-color: #990000; /* Darker red on hover, matching main button */
}

.apple-music-actions {
  margin-top: 1.5rem;
  padding: 1rem;
  background-color: rgba(255, 255, 255, 0.05);
  border-radius: 6px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.apple-music-button {
  display: inline-flex;
  align-items: center;
  color: var(--text-color);
  text-decoration: none;
  padding: 0.7rem 1.2rem;
  background-color: #000;
  border-radius: 4px;
  transition: background-color 0.2s;
}

.apple-music-button i {
  margin-right: 0.5rem;
}

.apple-music-button:hover {
  background-color: #333;
}

.apple-music-button.add-button {
  background-color: #2a6496;
  color: white;
}

.apple-music-button.add-button:hover {
  background-color: #1d4b72;
}

.album-cover-container {
  position: relative;
  display: inline-block;
}

.album-rating {
  position: absolute;
  top: 10px;
  left: 10px;
  background-color: rgba(0, 0, 0, 0.8);
  color: white;
  font-size: 1.5rem;
  font-weight: bold;
  padding: 6px 12px;
  border-radius: 4px;
  z-index: 2;
}

.album-cover {
  max-width: 100%;
  height: auto;
  border-radius: 6px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}

/* Typography-related styles */
.album-content {
  font-family: var(--font-sans);
  line-height: var(--line-height-body);
}

.album-title {
  font-family: var(--font-heading);
  font-size: 2.5rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.band-name {
  font-family: var(--font-heading);
  font-size: 1.75rem;
  font-weight: 600;
  margin-bottom: 1.5rem;
  color: var(--light-text);
  letter-spacing: -0.01em;
}

.reviews h3, .tracklist h3, .apple-music-embed h3 {
  font-family: var(--font-heading);
  font-size: 1.5rem;
  font-weight: 600;
  margin: 2rem 0 1.5rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--border-color);
  letter-spacing: -0.01em;
}

.review {
  margin-bottom: 2.5rem;
  padding: 1.5rem;
  background-color: rgba(0, 0, 0, 0.4);
  border-radius: 8px;
  border-left: 4px solid var(--accent-color);
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
}

.review-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.review-header h4 {
  font-family: var(--font-sans);
  font-size: 1.1rem;
  font-weight: 600;
  margin: 0;
}

.review-date {
  display: block;
  font-size: 0.9rem;
  color: var(--light-text);
  margin-bottom: 1.25rem;
  font-style: italic;
}

.review-text {
  font-family: var(--font-serif);
  font-size: 1.25rem;
  line-height: 1.7;
  margin-bottom: 1.5rem;
  color: var(--text-color);
  letter-spacing: 0.01em;
}

.review-text-empty {
  font-style: italic;
  color: #999;
  margin-bottom: 1rem;
}

.review-rating {
  background-color: var(--accent-color);
  padding: 0.3rem 0.6rem;
  border-radius: 4px;
  font-weight: 600;
  font-size: 1.1rem;
}

.meta-item {
  margin-bottom: 1rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.95rem;
  color: var(--light-text);
}

.album-meta {
  margin-top: 1.25rem;
}

.tracklist {
  margin-top: 2rem;
}

.tracklist ol {
  list-style-position: inside;
  padding-left: 0;
}

.tracklist li {
  padding: 0.6rem 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 1rem;
}

.song-info {
  display: flex;
  align-items: center;
}

.track-number {
  font-weight: 500;
  margin-right: 0.5rem;
  opacity: 0.8;
  min-width: 2.5rem;
}

.song-title {
  font-weight: normal;
}

.song-duration {
  font-size: 0.85rem;
  color: var(--light-text);
  font-family: monospace;
}

.back-link {
  font-weight: 500;
  font-size: 0.95rem;
}

.youtube-embed {
  margin-top: 2rem;
  padding: 1.5rem;
  background-color: rgba(0, 0, 0, 0.4);
  border-radius: 8px;
  border-left: 4px solid #ff0000;
}

.youtube-embed .video-container {
  position: relative;
  padding-bottom: 56.25%; /* 16:9 aspect ratio */
  height: 0;
  overflow: hidden;
  border-radius: 4px;
}

.youtube-embed .video-container iframe {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
}

.apple-music-embed .video-container iframe {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
}

.playlist-section {
  margin-top: 1.5rem;
  padding-top: 1rem;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.playlist-section h4 {
  font-size: 1.1rem;
  margin-bottom: 1rem;
}

.playlist-controls {
  display: flex;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.playlist-select {
  flex-grow: 1;
  padding: 0.5rem;
  background-color: rgba(0, 0, 0, 0.3);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 4px;
  font-size: 0.9rem;
}

.playlist-select:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.add-to-playlist-btn {
  padding: 0.5rem 1rem;
  background-color: #fa586a;
  color: white;
  border: none;
  border-radius: 4px;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.2s;
}

.add-to-playlist-btn:hover:not(:disabled) {
  background-color: #e64a5c;
}

.add-to-playlist-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.error-message {
  color: #ff6b6b;
  font-size: 0.9rem;
  margin-top: 0.5rem;
}

.success-message {
  color: #4cd964;
  font-size: 0.9rem;
  margin-top: 0.5rem;
}
</style> 