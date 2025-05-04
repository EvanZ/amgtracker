<template>
  <div class="home">
    <div class="hero">
      <h1>Discover the Best New Metal Albums</h1>
      <p>Stay updated with the latest and greatest releases across all metal genres</p>
      
      <div class="score-safety-badge" v-if="scoreSafety && scoreSafety.days !== null">
        <div class="badge-content">
          <div class="days-count">{{ scoreSafety.days }}</div>
          <div class="badge-label">DAYS SINCE LAST 4.0+ RATING</div>
        </div>
        <div class="badge-details" v-if="scoreSafety.last_high_rating">
          <router-link 
            :to="`/albums/${scoreSafety.last_high_rating.album_id}`" 
            class="album-link"
          >
            <div class="album-info">
              {{ scoreSafety.last_high_rating.band_name }} - {{ scoreSafety.last_high_rating.album_name }}
            </div>
            <div class="rating-info">
              Rating: {{ formatRating(scoreSafety.last_high_rating.rating) }} on {{ scoreSafety.last_high_rating.source }}
              <i class="fas fa-arrow-right view-icon"></i>
            </div>
          </router-link>
        </div>
      </div>
      
      <div class="scrape-section">
        <div class="date-filter">
          <label for="cutoff-date">Date:</label>
          <input 
            type="date" 
            id="cutoff-date" 
            v-model="cutoffDate"
            :max="todayFormatted"
            class="date-input"
          >
        </div>
        <div class="apple-music-toggle">
          <label class="toggle-label">
            <span class="toggle-text">Use Apple Music</span>
            <div class="toggle-wrapper">
              <input type="checkbox" class="toggle-input" v-model="enableAppleMusic">
              <div class="toggle-container">
                <span class="toggle-switch">
                  <i class="fab fa-apple apple-icon"></i>
                </span>
              </div>
            </div>
          </label>
        </div>
        <button @click="startScraping" class="btn btn-primary" :disabled="isScrapingActive">
          <i class="fas fa-sync-alt" :class="{ 'fa-spin': isScrapingActive }"></i>
          {{ isScrapingActive ? 'Scraping in progress...' : 'Scrape New Reviews' }}
        </button>
      </div>
      
      <div class="filters">
        <div class="filter-group">
          <label for="year">Year</label>
          <select id="year" v-model="filters.year" @change="applyFilters">
            <option :value="null">All Years</option>
            <option v-for="year in availableYears" :key="year" :value="year">{{ year }}</option>
          </select>
        </div>
        
        <div class="filter-group">
          <label for="min_rating">Rating</label>
          <select id="min_rating" v-model="filters.min_rating" @change="applyFilters">
            <option :value="null">All Ratings</option>
            <option :value="4.5">4.5+</option>
            <option :value="4.0">4.0+</option>
            <option :value="3.5">3.5+</option>
            <option :value="3.0">3.0+</option>
            <option :value="2.5">2.5+</option>
          </select>
        </div>
        
        <div class="filter-group apple-music-filter">
          <label class="toggle-label">
            <span class="toggle-text">Apple Music Only</span>
            <div class="toggle-wrapper">
              <input type="checkbox" class="toggle-input" v-model="filters.hasAppleMusic" @change="applyFilters">
              <div class="toggle-container">
                <span class="toggle-switch">
                  <i class="fab fa-apple apple-icon"></i>
                </span>
              </div>
            </div>
          </label>
        </div>
        
        <button @click="clearFilters" class="btn btn-secondary">
          <i class="fas fa-times"></i> Clear Filters
        </button>
      </div>
    </div>
    
    <p class="sort-info">Albums are sorted by most recent review date</p>
    
    <div v-if="loading && !albums.length" class="loading-container">
      <div class="spinner"></div>
      <p>Loading albums...</p>
    </div>
    
    <div v-if="error" class="error-message">
      {{ error }}
    </div>
    
    <div v-else-if="albums.length === 0" class="no-results">
      <p>No albums found. Try changing your filters or scrape new albums.</p>
    </div>
    
    <div v-else class="albums-container">
      <div class="grid">
        <div v-for="album in uniqueAlbums" :key="album.id" 
             class="card" 
             :class="{
               'card-cold': album.avg_rating && album.avg_rating <= 2.0,
               'card-hot': album.avg_rating && album.avg_rating >= 4.0,
               'card-new': $root.recentlyAddedAlbumId === album.id
             }">
          <router-link :to="`/albums/${album.id}`">
            <div class="card-image">
              <img :src="album.album_art_url || '/placeholder-album.jpg'" :alt="`${album.band_name} - ${album.album_name}`">
              <div v-if="album.avg_rating" class="album-rating">{{ formatRating(album.avg_rating) }}</div>
              <a 
                v-if="album.apple_music_url" 
                :href="album.apple_music_url" 
                target="_blank" 
                rel="noopener noreferrer" 
                class="apple-music-badge"
                @click.stop
              >
                <i class="fab fa-apple"></i>
              </a>
              <div v-if="$root.recentlyAddedAlbumId === album.id" class="new-album-badge">NEW!</div>
            </div>
            <div class="card-content">
              <h3 class="card-title">{{ album.band_name }}</h3>
              <p class="album-name"><em>{{ album.album_name }}</em></p>
              <div class="date-section">
                <p v-if="getReviewDate(album)" class="review-date">
                  <i class="fas fa-calendar-alt"></i> Reviewed: {{ formatDate(getReviewDate(album)) }}
                </p>
                <p v-else class="release-date">
                  <i class="fas fa-calendar"></i> Released: {{ formatDate(album.release_date) }}
                </p>
              </div>
              <p v-if="album.genre" class="genre">{{ album.genre }}</p>
              <!-- <div class="card-footer">
                <p v-if="getReviewSources(album)" class="review-source">
                  {{ getReviewSources(album) }}
                </p>
              </div> -->
            </div>
          </router-link>
          <div class="card-actions">
            <button 
              class="delete-button" 
              title="Delete album"
              @click.stop="confirmDelete(album)"
            >
              <i class="fas fa-trash"></i>
            </button>
          </div>
        </div>
      </div>
      
      <div ref="infiniteScrollTrigger" class="infinite-scroll-trigger">
        <div v-if="pagination && pagination.page < pagination.pages" class="load-more-indicator">
          <i class="fas fa-arrow-down"></i> Scroll for more albums
        </div>
      </div>
      
      <div v-if="pagination && pagination.page < pagination.pages && !loading" class="load-more-container">
        <button @click="loadMoreAlbums" class="btn btn-secondary load-more-btn">
          <i class="fas fa-plus-circle"></i> Load More Albums
        </button>
      </div>
      
      <div v-if="loading && albums.length > 0" class="loading-more">
        <i class="fas fa-spinner fa-spin"></i> Loading more albums...
      </div>
      
      <div v-if="debug" class="pagination-debug">
        <p>
          <strong>Page:</strong> {{ pagination?.page || 0 }} / {{ pagination?.pages || 0 }} |
          <strong>Total Albums:</strong> {{ pagination?.total || 0 }} |
          <strong>Current Loaded:</strong> {{ albums.length }}
        </p>
        <p v-if="pagination && pagination.page >= pagination.pages" class="end-message">
          <i class="fas fa-check-circle"></i> You've reached the end of the albums list.
        </p>
      </div>
    </div>
    
    <div class="about-section">
      <h2>About This Project</h2>
      <p>
        This application tracks the best new metal releases across various genres including death metal, 
        doom metal, black metal, thrash metal, and more. Data is scraped from metal review websites and 
        stored in a local database.
      </p>
      <p>
        Features include:
      </p>
      <ul>
        <li>Automatic scraping of metal album reviews</li>
        <li>Album details including band name, album name, songs, and album art</li>
        <li>Integration with Apple Music to add albums to yearly playlists</li>
        <li>Filter albums by genre and release year</li>
      </ul>
    </div>
    
    <!-- Confirmation Dialog -->
    <div v-if="showDeleteConfirm" class="delete-confirmation-modal">
      <div class="modal-content">
        <h3>Delete Album</h3>
        <p>Are you sure you want to delete <strong>{{ albumToDelete?.band_name }} - {{ albumToDelete?.album_name }}</strong>?</p>
        <p class="warning">This action cannot be undone.</p>
        <div class="modal-actions">
          <button @click="cancelDelete" class="btn btn-secondary">Cancel</button>
          <button @click="confirmDeleteAction" class="btn btn-danger">Delete</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted, watch, nextTick, onBeforeUnmount } from 'vue'
import { useAlbumsStore } from '../store/albums'
import { storeToRefs } from 'pinia'
import { scraperApi, albumsApi } from '../services/api'
import { format } from 'date-fns'

export default {
  name: 'HomeView',
  setup() {
    const albumsStore = useAlbumsStore()
    const { albums, loading, error, pagination, filters } = storeToRefs(albumsStore)
    const { fetchAlbums, nextPage, setFilters, clearFilters } = albumsStore
    
    const isLoading = ref(false)
    const isScrapingActive = ref(false)
    const cutoffDate = ref(getDefaultDate())
    const enableAppleMusic = ref(true)
    const infiniteScrollTrigger = ref(null)
    const observer = ref(null)
    const debug = ref(true)
    const scoreSafety = ref(null)
    
    // Format today's date for the max attribute of the date input
    const todayFormatted = computed(() => {
      const today = new Date()
      return formatDateForInput(today)
    })
    
    // Available years for the year filter
    const availableYears = computed(() => {
      const currentYear = new Date().getFullYear()
      const years = []
      for (let year = currentYear; year >= currentYear - 5; year--) {
        years.push(year)
      }
      return years
    })
    
    // Ensure we have unique albums
    const uniqueAlbums = computed(() => {
      // Create a Map to store unique albums by ID
      const uniqueMap = new Map();
      
      // Process each album, keeping only the first occurrence by ID
      albums.value.forEach(album => {
        if (!uniqueMap.has(album.id)) {
          uniqueMap.set(album.id, album);
        }
      });
      
      // Convert the Map values back to an array
      return Array.from(uniqueMap.values());
    })
    
    // Get a default date (1 month ago)
    function getDefaultDate() {
      const today = new Date()
      const oneMonthAgo = new Date(today)
      oneMonthAgo.setMonth(today.getMonth() - 1)
      return formatDateForInput(oneMonthAgo)
    }
    
    // Format a date for the date input (YYYY-MM-DD)
    function formatDateForInput(date) {
      const year = date.getFullYear()
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      return `${year}-${month}-${day}`
    }
    
    // Format date for display
    const formatDate = (dateString) => {
      try {
        const date = new Date(dateString)
        return format(date, 'MMM d, yyyy')
      } catch (e) {
        return dateString
      }
    }
    
    // Format rating for display
    const formatRating = (rating) => {
      return rating ? rating.toFixed(1) : 'N/A'
    }
    
    // Get review sources
    const getReviewSources = (album) => {
      if (album.reviews && album.reviews.length > 0) {
        // Get unique sources
        const sources = [...new Set(album.reviews.map(review => review.source))]
        return sources.join(', ')
      }
      return null
    }
    
    // Get most recent review date
    const getReviewDate = (album) => {
      if (album.reviews && album.reviews.length > 0) {
        // Filter reviews with valid dates
        const reviewsWithDates = album.reviews
          .filter(review => review.review_date)
          .map(review => ({
            ...review,
            date: new Date(review.review_date)
          }))
        
        if (reviewsWithDates.length === 0) return null
        
        // Sort by date descending and get the most recent one
        reviewsWithDates.sort((a, b) => b.date - a.date)
        return reviewsWithDates[0].review_date
      }
      return null
    }
    
    // Apply filters
    const applyFilters = () => {
      albumsStore.setFilters({ ...filters.value })
    }
    
    // Start scraping
    const startScraping = async () => {
      isLoading.value = true
      isScrapingActive.value = true
      
      try {
        console.log("Starting scrape operation with cutoff date:", cutoffDate.value, "Apple Music:", enableAppleMusic.value)
        
        const response = await fetch('/scrape', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify({ 
            cutoff_date: cutoffDate.value,
            apple_music: enableAppleMusic.value 
          })
        })
        
        console.log("Direct fetch response status:", response.status)
        const data = await response.json()
        console.log("Direct fetch response data:", data)
        
        // Fetch albums after a delay (to show any immediately processed albums)
        setTimeout(() => {
          console.log("Fetching albums after scrape initial batch...")
          // Reset to page 1 to show newest albums
          albumsStore.setPage(1)
          fetchAlbums()
          isLoading.value = false
          // Note: isScrapingActive stays true until we receive the finish notification
        }, 3000)
      } catch (error) {
        console.error('Error starting scraper:', error)
        
        // Show error details to help with debugging
        if (error.response) {
          console.error('Error response:', error.response.data)
          console.error('Error status:', error.response.status)
          alert(`Scraping failed: ${error.response.status} - ${JSON.stringify(error.response.data)}`)
        } else if (error.request) {
          console.error('Error request:', error.request)
          alert('Scraping failed: No response from server')
        } else {
          console.error('Error message:', error.message)
          alert(`Scraping failed: ${error.message}`)
        }
        
        isLoading.value = false
        isScrapingActive.value = false
      }
    }
    
    // Handle scraping finished event
    const handleScrapingFinished = (event) => {
      console.log('Scraping finished event received:', event.detail)
      
      // Update UI state
      isScrapingActive.value = false
      
      // Fetch latest albums to show the results
      albumsStore.setPage(1)
      fetchAlbums()
      
      // Refresh score safety data
      fetchScoreSafety()
    }
    
    // Handle score safety update event (triggered by new high-rated albums)
    const handleScoreSafetyUpdate = () => {
      console.log('Score safety update event received')
      fetchScoreSafety()
    }
    
    // Setup intersection observer for infinite scrolling
    const setupInfiniteScroll = () => {
      // Disconnect existing observer if any
      if (observer.value) {
        observer.value.disconnect()
        console.log('Infinite scroll: Disconnected previous observer')
      }
      
      // Only set up the observer if we have more pages to load
      if (pagination.value.page >= pagination.value.pages) {
        console.log('Infinite scroll: All pages loaded, no need for observer', pagination.value)
        return;
      }
      
      // Setup new observer
      observer.value = new IntersectionObserver((entries) => {
        console.log('Infinite scroll: Observer callback triggered', {
          isIntersecting: entries[0].isIntersecting,
          isLoading: loading.value,
          currentPage: pagination.value.page,
          totalPages: pagination.value.pages,
          hasNextPage: pagination.value.page < pagination.value.pages
        })
        
        // If the trigger element is visible and we're not already loading
        if (entries[0].isIntersecting && !loading.value && pagination.value.page < pagination.value.pages) {
          console.log('Infinite scroll: Loading next page', pagination.value.page + 1)
          nextPage()
        }
      }, {
        root: null, // Use viewport as root
        rootMargin: '0px 0px 300px 0px', // Load more when within 300px of bottom (increased from 200px)
        threshold: 0.1 // Trigger when 10% of the element is visible
      })
      
      // Start observing the trigger element
      if (infiniteScrollTrigger.value) {
        observer.value.observe(infiniteScrollTrigger.value)
        console.log('Infinite scroll: Started observing trigger element')
      } else {
        console.warn('Infinite scroll: Trigger element not found in DOM')
      }
      
      // Check if content is shorter than viewport, which would prevent infinite scroll from triggering
      setTimeout(() => {
        const windowHeight = window.innerHeight;
        const documentHeight = document.documentElement.scrollHeight;
        const bottomTriggerVisible = documentHeight <= windowHeight;
        
        console.log('Infinite scroll: Content height check', {
          windowHeight,
          documentHeight,
          bottomTriggerVisible
        });
        
        // If the bottom trigger is immediately visible without scrolling,
        // we should load the next page immediately
        if (bottomTriggerVisible && !loading.value && pagination.value.page < pagination.value.pages) {
          console.log('Infinite scroll: Content shorter than viewport, loading next page immediately');
          nextPage();
        }
      }, 300); // Delay to ensure DOM is fully rendered
    }
    
    // Watch for changes in the albums array or pagination to update the infinite scroll
    watch(
      [
        () => albums.value.length,
        () => pagination.value.page,
        () => pagination.value.pages
      ],
      () => {
        console.log('Albums or pagination changed:', {
          albumCount: albums.value.length,
          page: pagination.value.page,
          pages: pagination.value.pages
        })
        
        nextTick(() => {
          console.log('Next tick after albums/pagination change, setting up infinite scroll')
          setupInfiniteScroll()
        })
      }
    )
    
    // Function to manually load more albums
    const loadMoreAlbums = () => {
      console.log('Manual load more triggered')
      if (pagination.value.page < pagination.value.pages && !loading.value) {
        nextPage()
      }
    }
    
    // Fetch the score safety data
    const fetchScoreSafety = async () => {
      try {
        const data = await albumsApi.getScoreSafety()
        scoreSafety.value = data
        console.log('Score safety data:', data)
      } catch (error) {
        console.error('Error fetching score safety:', error)
      }
    }
    
    // Load initial data on component mount
    onMounted(async () => {
      try {
        await fetchAlbums() // Make sure data is loaded when component mounts
        fetchScoreSafety() // Fetch score safety data
        
        nextTick(() => {
          setupInfiniteScroll() // Setup infinite scroll after data is loaded
        })
        
        // Listen for scraping finished event
        document.addEventListener('scraping:finished', handleScrapingFinished)
        
        // Listen for score safety update event
        document.addEventListener('score-safety:update', handleScoreSafetyUpdate)
      } catch (err) {
        console.error('Error loading initial data:', err)
      }
    })
    
    onUnmounted(() => {
      // Clean up observer
      if (observer.value) {
        observer.value.disconnect()
      }
      
      // Remove event listeners
      document.removeEventListener('scraping:finished', handleScrapingFinished)
      document.removeEventListener('score-safety:update', handleScoreSafetyUpdate)
    })
    
    // Watch for Apple Music filter changes for debugging
    watch(() => filters.value.hasAppleMusic, (newValue) => {
      console.log('Apple Music filter changed:', newValue);
    });
    
    // Delete album functionality
    const showDeleteConfirm = ref(false)
    const albumToDelete = ref(null)
    
    const confirmDelete = (album) => {
      albumToDelete.value = album
      showDeleteConfirm.value = true
    }
    
    const cancelDelete = () => {
      showDeleteConfirm.value = false
      albumToDelete.value = null
    }
    
    const confirmDeleteAction = async () => {
      if (!albumToDelete.value) return
      
      try {
        // Check if the album has any high ratings (>= 4) before deletion
        const hasHighRating = albumToDelete.value.reviews && 
          albumToDelete.value.reviews.some(review => review.rating >= 4)
        
        await albumsStore.deleteAlbum(albumToDelete.value.id)
        
        // If the album had high ratings, refresh the score safety data
        if (hasHighRating) {
          console.log('Album had high rating, refreshing score safety data')
          fetchScoreSafety()
        }
        
        // Show success message
        alert(`Album "${albumToDelete.value.band_name} - ${albumToDelete.value.album_name}" has been deleted.`)
      } catch (error) {
        // Show error message
        alert(`Failed to delete album: ${error.message || 'Unknown error'}`)
      } finally {
        showDeleteConfirm.value = false
        albumToDelete.value = null
      }
    }
    
    // Return values and methods for the template
    return {
      albums,
      uniqueAlbums,
      loading,
      error,
      pagination,
      filters,
      cutoffDate,
      isLoading,
      todayFormatted,
      availableYears,
      infiniteScrollTrigger,
      debug,
      
      fetchAlbums,
      startScraping,
      formatDate,
      formatRating,
      getReviewSources,
      getReviewDate,
      applyFilters,
      clearFilters,
      loadMoreAlbums,
      nextPage,
      showDeleteConfirm,
      albumToDelete,
      confirmDelete,
      cancelDelete,
      confirmDeleteAction,
      enableAppleMusic,
      isScrapingActive,
      scoreSafety
    }
  }
}
</script>

<style scoped>
.hero {
  text-align: center;
  padding: 2rem 1rem;
  margin-bottom: 1.5rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
  position: relative;
}

.hero h1 {
  font-family: var(--font-heading);
  font-size: 2.75rem;
  margin-bottom: 1.25rem;
  text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.5);
  letter-spacing: -0.02em;
  font-weight: 700;
  line-height: 1.2;
}

.hero p {
  font-size: 1.25rem;
  max-width: 650px;
  margin: 0 auto 1.75rem;
  color: var(--light-text);
  font-weight: 400;
  line-height: 1.6;
}

.score-safety-badge {
  background-color: var(--accent-color);
  color: white;
  border-radius: 8px;
  padding: 1.25rem;
  margin: 1.5rem auto;
  max-width: 400px;
  text-align: center;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  position: relative;
  overflow: hidden;
}

.score-safety-badge::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0) 100%);
  pointer-events: none;
}

.score-safety-badge:hover {
  transform: translateY(-3px);
  box-shadow: 0 6px 15px rgba(0, 0, 0, 0.4);
}

.badge-content {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
}

.days-count {
  font-size: 3.5rem;
  font-weight: 700;
  line-height: 1;
  font-family: var(--font-heading);
  text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.3);
}

.badge-label {
  font-size: 0.9rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  max-width: 150px;
  text-align: left;
  line-height: 1.3;
}

.badge-details {
  margin-top: 0.75rem;
  padding-top: 0.75rem;
  border-top: 1px solid rgba(255, 255, 255, 0.3);
  font-size: 0.9rem;
}

.album-link {
  color: white;
  text-decoration: none;
  display: block;
  transition: opacity 0.3s ease;
}

.album-link:hover {
  opacity: 0.9;
}

.album-info {
  font-weight: 600;
  margin-bottom: 0.25rem;
}

.rating-info {
  font-size: 0.85rem;
  opacity: 0.9;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
}

.view-icon {
  opacity: 0;
  transform: translateX(-5px);
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.album-link:hover .view-icon {
  opacity: 1;
  transform: translateX(0);
}

.scrape-section {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.filters {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
  gap: 1rem;
}

.filter-group {
  display: flex;
  align-items: center;
}

.filter-group label {
  margin-right: 0.5rem;
  color: var(--light-text);
  font-weight: 500;
  font-size: 0.95rem;
}

.filter-group select, 
.date-input {
  padding: 0.5rem;
  border: 1px solid #444;
  border-radius: 4px;
  background-color: #222;
  color: var(--light-text);
}

.date-filter {
  display: flex;
  align-items: center;
}

.date-filter label {
  margin-right: 0.5rem;
  font-weight: 500;
  color: var(--light-text);
}

.toggle-label {
  display: flex;
  align-items: center;
  cursor: pointer;
  gap: 10px;
  user-select: none;
}

.toggle-text {
  margin-right: 10px;
  color: var(--light-text);
  font-weight: 500;
  font-size: 0.95rem;
}

.toggle-wrapper {
  position: relative;
  display: inline-block;
}

.toggle-input {
  opacity: 0;
  width: 0;
  height: 0;
  position: absolute;
  z-index: 1;
}

.toggle-container {
  position: relative;
  display: inline-block;
  width: 46px;
  height: 24px;
  border-radius: 12px;
  background-color: #444;
  transition: background-color 0.3s ease;
}

.toggle-switch {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background-color: white;
  transition: transform 0.3s ease, background-color 0.3s ease;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

/* Apple icon styling */
.apple-icon {
  color: var(--accent-color);
  font-size: 14px;
  opacity: 0;
  transition: opacity 0.3s ease, color 0.3s ease, transform 0.3s ease;
  transform: scale(0.5);
}

/* When checked - background color change */
.toggle-input:checked ~ .toggle-container {
  background-color: var(--accent-color);
}

/* When checked - switch movement */
.toggle-input:checked ~ .toggle-container .toggle-switch {
  transform: translateX(22px);
  background-color: white;
}

/* Show Apple icon when toggle is on with animation and higher specificity */
.toggle-label .toggle-input:checked ~ .toggle-container .toggle-switch .apple-icon {
  opacity: 1 !important;
  color: var(--accent-color) !important;
  transform: scale(1) !important;
}

/* Fix Apple icon visibility in light mode */
.light-theme .apple-icon {
  color: white !important;
}

.light-theme .toggle-label .toggle-input:checked ~ .toggle-container .toggle-switch .apple-icon {
  color: var(--accent-color) !important;
}

.sort-info {
  text-align: center;
  margin-bottom: 1.25rem;
  color: var(--light-text);
  font-style: italic;
  font-size: 0.95rem;
}

.loading-container {
  text-align: center;
  padding: 2rem;
  margin: 2rem 0;
}

.loading-more {
  text-align: center;
  padding: 1rem;
  margin-top: 1rem;
}

.spinner {
  display: inline-block;
  width: 40px;
  height: 40px;
  margin: 0 auto;
  border: 4px solid rgba(0, 0, 0, 0.1);
  border-radius: 50%;
  border-top-color: var(--primary-color);
  animation: spin 1s ease-in-out infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.error-message {
  text-align: center;
  padding: 2rem;
  margin: 2rem 0;
  color: var(--error-color);
}

.no-results {
  text-align: center;
  padding: 2rem;
  margin: 2rem 0;
}

.albums-container {
  margin-bottom: 2rem;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 1.5rem;
  margin-bottom: 1rem;
}

.card {
  background-color: var(--secondary-color);
  border-radius: 8px;
  overflow: hidden;
  transition: transform 0.3s ease;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
  position: relative;
}

.card:hover {
  transform: translateY(-5px);
}

.card a {
  text-decoration: none;
  color: inherit;
}

.card-image {
  position: relative;
  overflow: hidden;
  border-radius: 6px 6px 0 0;
  height: 200px;
}

.card-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.card:hover .card-image img {
  transform: scale(1.05);
}

.album-rating {
  position: absolute;
  top: 10px;
  left: 10px;
  background-color: rgba(0, 0, 0, 0.8);
  color: white;
  font-size: 1.2rem;
  font-weight: 600;
  padding: 4px 8px;
  border-radius: 4px;
  z-index: 2;
}

.card-content {
  padding: 1rem;
}

.card-title {
  font-family: var(--font-heading);
  margin: 0 0 0.5rem;
  font-size: 1.2rem;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.album-name {
  color: var(--light-text);
  margin: 0 0 0.5rem;
  font-size: 1rem;
  font-weight: 500;
}

.infinite-scroll-trigger {
  width: 100%;
  height: 60px;
  margin-top: 20px;
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
}

.load-more-indicator {
  color: #ffffff;
  font-size: 0.9rem;
  padding: 0.5rem 1rem;
  border-radius: 20px;
  background-color: rgba(255, 255, 255, 0.1);
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.load-more-indicator i {
  animation: bounce 1s infinite alternate;
}

@keyframes bounce {
  from { transform: translateY(-3px); }
  to { transform: translateY(3px); }
}

.date-section {
  margin: 0.5rem 0;
  padding: 0.25rem 0;
  border-top: 1px solid var(--border-color);
  border-bottom: 1px solid var(--border-color);
}

.review-date, .release-date {
  font-size: 0.9rem;
  color: var(--light-text);
  margin-bottom: 0.25rem;
  display: block;
}

.light-theme .review-date,
.light-theme .release-date {
  color: rgba(0, 0, 0, 0.7);
  font-weight: 500;
}

.review-date {
  color: #ffffff;
  font-weight: 500;
}

.light-theme .review-date {
  color: rgba(0, 0, 0, 0.85);
}

.genre {
  color: var(--light-text);
  font-size: 0.9rem;
  margin: 0.5rem 0;
}

.light-theme .genre {
  color: rgba(0, 0, 0, 0.7);
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 0.5rem;
}

.rating {
  font-weight: 600;
  font-size: 1.2rem;
  color: var(--text-color);
}

.light-theme .rating {
  color: rgba(0, 0, 0, 0.85);
  font-weight: 700;
}

.review-source {
  font-size: 0.85rem;
  color: var(--light-text);
  font-style: italic;
}

.light-theme .review-source {
  color: rgba(0, 0, 0, 0.6);
}

.about-section {
  background-color: var(--secondary-color);
  padding: 2rem;
  border-radius: 8px;
  margin-top: 3rem;
}

.about-section h2 {
  font-family: var(--font-heading);
  margin-bottom: 1.5rem;
  text-align: center;
  font-size: 2.25rem;
  letter-spacing: -0.02em;
}

.about-section p, .about-section ul {
  margin-bottom: 1.5rem;
  line-height: var(--line-height-body);
}

.about-section li {
  margin-bottom: 0.75rem;
  line-height: var(--line-height-body);
}

.pagination-debug {
  text-align: center;
  margin-top: 1rem;
  padding: 1rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
}

.pagination-debug p {
  margin: 0.5rem 0;
}

.pagination-debug strong {
  font-weight: 600;
}

.end-message {
  color: #ffffff;
  font-style: italic;
}

.load-more-container {
  display: flex;
  justify-content: center;
  margin-top: 2rem;
}

.load-more-btn {
  padding: 0.8rem 1.5rem;
  background-color: var(--secondary-color);
  border: 2px solid #ffffff;
  color: #ffffff;
  border-radius: 30px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  transition: all 0.3s ease;
}

.load-more-btn:hover {
  background-color: rgba(255, 255, 255, 0.2);
  color: white;
}

.load-more-btn i {
  font-size: 1.1rem;
}

.light-theme .hero {
  background-color: var(--card-bg);
  border: 1px solid var(--border-color);
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.light-theme .band-name,
.light-theme .date-added {
  color: rgba(0, 0, 0, 0.7);
}

.light-theme .score-safety-badge {
  box-shadow: 0 4px 12px rgba(230, 57, 70, 0.2);
}

.light-theme .filter-group label {
  color: rgba(0, 0, 0, 0.85);
}

.light-theme .sort-info {
  color: rgba(0, 0, 0, 0.65);
  font-weight: 500;
}

.light-theme .date-input {
  background-color: white;
  border: 1px solid rgba(0, 0, 0, 0.2);
  color: rgba(0, 0, 0, 0.9);
}

.light-theme .toggle-text {
  color: rgba(0, 0, 0, 0.75);
}

.light-theme .year-filter {
  background-color: #f5f5f5;
  color: rgba(0, 0, 0, 0.85);
}

.light-theme .card-new {
  animation: highlight-new-light 5s ease;
}

@keyframes highlight-new-light {
  0%, 20% { box-shadow: 0 0 0 2px #d32f2f, 0 4px 12px rgba(0, 0, 0, 0.1); }
  40% { box-shadow: 0 0 0 0 #d32f2f, 0 4px 12px rgba(0, 0, 0, 0.07); }
  60% { box-shadow: 0 0 0 2px #d32f2f, 0 4px 12px rgba(0, 0, 0, 0.1); }
  80% { box-shadow: 0 0 0 0 #d32f2f, 0 4px 12px rgba(0, 0, 0, 0.07); }
  100% { box-shadow: 0 0 0 0 transparent, 0 4px 12px rgba(0, 0, 0, 0.07); }
}

.date-input, .filter-select {
  padding: 0.6rem 1rem;
  border-radius: var(--border-radius);
  border: 1px solid var(--input-border);
  background-color: var(--input-bg);
  color: var(--input-text);
  font-size: 0.95rem;
  font-family: var(--font-sans);
  width: 100%;
}

.filter-select {
  appearance: none;
  background-image: url("data:image/svg+xml;charset=UTF-8,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3e%3cpolyline points='6 9 12 15 18 9'%3e%3c/polyline%3e%3c/svg%3e");
  background-repeat: no-repeat;
  background-position: right 0.7rem center;
  background-size: 1em;
}

/* Ice effect for cold-rated albums (rating <= 2.0) */
.card-cold {
  position: relative;
  overflow: hidden;
  border: none !important;
  box-shadow: 0 0 15px 2px rgba(116, 215, 255, 0.6) !important;
  animation: iceShimmer 3s ease-in-out infinite, iceShiver 0.5s linear infinite;
}

.card-cold::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, 
    rgba(116, 215, 255, 0.2), 
    rgba(164, 226, 255, 0.7), 
    rgba(116, 215, 255, 0.2)
  );
  background-size: 200% 100%;
  animation: fireGradientMove 4s ease infinite;
  z-index: 1;
}

.card-cold::after {
  content: "";
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, 
    rgba(116, 215, 255, 0.2), 
    rgba(164, 226, 255, 0.7), 
    rgba(116, 215, 255, 0.2)
  );
  background-size: 200% 100%;
  animation: fireGradientMove 4s ease infinite reverse;
  z-index: 1;
}

.card-cold .card-content {
  position: relative;
  background: radial-gradient(
    circle at bottom left,
    rgba(164, 226, 255, 0.1),
    transparent 50%
  );
}

/* Flame effect for hot-rated albums (rating >= 4.0) */
.card-hot {
  position: relative;
  overflow: hidden;
  border: none !important;
  box-shadow: 0 0 10px 2px rgba(255, 165, 0, 0.7);
  animation: fireFlicker 3s infinite alternate;
}

.card-hot::before,
.card-hot::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  height: 6px;
  background: linear-gradient(90deg, rgba(255, 140, 0, 0.7), rgba(255, 69, 0, 0.9), rgba(255, 140, 0, 0.7));
  background-size: 200% 100%;
  animation: fireGradientMove 4s ease infinite;
}

.card-hot::before {
  top: 0;
}

.card-hot::after {
  bottom: 0;
}

.card-hot .card-content {
  position: relative;
  background: radial-gradient(
    circle at bottom right,
    rgba(255, 143, 63, 0.1),
    transparent 50%
  );
}

.card-hot .rating {
  font-weight: 600;
  position: relative;
  display: inline-block;
  padding: 2px 8px;
}

.card-hot .rating::after {
  content: "🔥";
  position: absolute;
  right: -1em;
  top: 0.5em;
  font-size: 14px;
  animation: fireEmoji 1s ease-in-out infinite;
  transform-origin: center;
}

.card-cold .rating {
  font-weight: 600;
  position: relative;
  display: inline-block;
  padding: 2px 8px;
}

.card-cold .rating::after {
  content: "❄️";
  position: absolute;
  right: -1em;
  top: 0.5em;
  font-size: 14px;
  animation: iceEmoji 1.5s ease-in-out infinite;
  transform-origin: center;
}

.apple-music-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  background-color: rgba(0, 0, 0, 0.7);
  color: white;
  font-size: 1rem;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  z-index: 2;
  transition: transform 0.2s ease, background-color 0.2s ease;
}

.apple-music-badge:hover {
  transform: scale(1.2);
  background-color: rgba(0, 0, 0, 0.9);
}

.apple-music-badge i {
  margin: 0;
  color: white !important;
}

/* Add specific light theme styling to ensure Apple Music badge remains visible */
.light-theme .apple-music-badge {
  background-color: var(--accent-color);
}

.light-theme .apple-music-badge:hover {
  background-color: var(--accent-color-hover);
}

/* Animation keyframes */
@keyframes fireFlicker {
  0% { box-shadow: 0 0 10px 2px rgba(255, 165, 0, 0.7); }
  25% { box-shadow: 0 0 12px 3px rgba(255, 165, 0, 0.8); }
  50% { box-shadow: 0 0 8px 1px rgba(255, 165, 0, 0.6); }
  75% { box-shadow: 0 0 11px 3px rgba(255, 165, 0, 0.75); }
  100% { box-shadow: 0 0 10px 2px rgba(255, 165, 0, 0.7); }
}

@keyframes fireGradientMove {
  0% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}

@keyframes iceShimmer {
  0% { opacity: 0.7; }
  50% { opacity: 0.9; }
  100% { opacity: 0.7; }
}

@keyframes iceShiver {
  0% { transform: translateX(0) translateY(0); }
  25% { transform: translateX(1px) translateY(-1px); }
  50% { transform: translateX(0) translateY(0); }
  75% { transform: translateX(-1px) translateY(1px); }
  100% { transform: translateX(0) translateY(0); }
}

@keyframes fireEmoji {
  0% { transform: scale(1) rotate(0deg); }
  25% { transform: scale(1.1) rotate(5deg); }
  50% { transform: scale(1) rotate(0deg); }
  75% { transform: scale(1.1) rotate(-5deg); }
  100% { transform: scale(1) rotate(0deg); }
}

@keyframes iceEmoji {
  0% { transform: scale(1) rotate(0deg); opacity: 0.8; }
  50% { transform: scale(1.1) rotate(10deg); opacity: 1; }
  100% { transform: scale(1) rotate(0deg); opacity: 0.8; }
}

/* Delete Button Styles */
.card-actions {
  position: absolute;
  bottom: 10px;
  right: 10px;
  z-index: 10;
}

.delete-button {
  background-color: rgba(0, 0, 0, 0.6);
  color: white;
  border: none;
  border-radius: 50%;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: background-color 0.2s, transform 0.2s;
  opacity: 0.7;
}

.delete-button:hover {
  background-color: rgba(220, 53, 69, 0.8);
  transform: scale(1.1);
  opacity: 1;
}

/* Confirmation Modal Styles */
.delete-confirmation-modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background-color: var(--secondary-color);
  border-radius: 8px;
  padding: 2rem;
  width: 90%;
  max-width: 500px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
}

.modal-content h3 {
  margin-top: 0;
  color: var(--accent-color);
  font-family: var(--font-heading);
  font-size: 1.5rem;
  font-weight: 600;
  letter-spacing: -0.01em;
  margin-bottom: 1rem;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
  margin-top: 2rem;
}

.btn-danger {
  background-color: #dc3545;
  color: white;
}

.btn-danger:hover {
  background-color: #c82333;
}

.warning {
  color: #dc3545;
  font-weight: 600;
  margin-top: 0.5rem;
}

.new-album-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  background-color: #c20000;
  color: white;
  font-size: 0.75rem;
  padding: 4px 8px;
  font-weight: 600;
  border-radius: 4px;
  z-index: 2;
  animation: pulse 2s infinite;
}

/* Animation for new albums */
.card-new {
  animation: highlight-new 5s ease;
  position: relative;
  z-index: 2;
}

@keyframes highlight-new {
  0% {
    box-shadow: 0 0 0px rgba(194, 0, 0, 0);
    transform: scale(1);
  }
  10% {
    box-shadow: 0 0 30px rgba(194, 0, 0, 0.8);
    transform: scale(1.03);
  }
  20% {
    box-shadow: 0 0 20px rgba(194, 0, 0, 0.6);
    transform: scale(1.02);
  }
  30% {
    box-shadow: 0 0 30px rgba(194, 0, 0, 0.8);
    transform: scale(1.03);
  }
  40% {
    box-shadow: 0 0 20px rgba(194, 0, 0, 0.6);
    transform: scale(1.02);
  }
  50% {
    box-shadow: 0 0 30px rgba(194, 0, 0, 0.8);
    transform: scale(1.03);
  }
  100% {
    box-shadow: 0 0 0px rgba(194, 0, 0, 0);
    transform: scale(1);
  }
}

@keyframes pulse {
  0% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.1);
  }
  100% {
    transform: scale(1);
  }
}

.light-theme .year-filter, 
.light-theme select,
.light-theme .filter-select {
  background-color: #ffffff;
  border: 1px solid rgba(0, 0, 0, 0.2);
  color: rgba(0, 0, 0, 0.85);
}

.filter-group select,
.date-input, 
.filter-select {
  padding: 0.6rem 1rem;
  border-radius: var(--border-radius);
  border: 1px solid var(--input-border);
  background-color: var(--input-bg);
  color: var(--input-text);
  font-size: 0.95rem;
  font-family: var(--font-sans);
  width: 100%;
}
</style> 