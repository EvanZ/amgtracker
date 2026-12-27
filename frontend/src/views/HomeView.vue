<template>
  <div class="home">
    <section class="collection-controls" aria-label="Album collection controls">
      <div class="collection-heading">
        <div class="collection-title">
          <h1>Metal albums</h1>
          <div v-if="scoreSafety && scoreSafety.days !== null" class="rating-status">
            <i class="fas fa-star" aria-hidden="true"></i>
            <router-link
              v-if="scoreSafety.last_high_rating"
              :to="`/albums/${scoreSafety.last_high_rating.album_id}`"
              :title="`${scoreSafety.last_high_rating.band_name} — ${scoreSafety.last_high_rating.album_name} · ${formatRating(scoreSafety.last_high_rating.rating)}/5`"
            >
              <strong>{{ scoreSafety.days }}{{ scoreSafety.days === 1 ? ' day' : ' days' }}</strong> since last 4.0+
            </router-link>
            <span v-else><strong>{{ scoreSafety.days }}{{ scoreSafety.days === 1 ? ' day' : ' days' }}</strong> since last 4.0+</span>
          </div>
        </div>

        <details class="refresh-menu">
          <summary>
            <i class="fas fa-sync-alt" :class="{ 'fa-spin': isScrapingActive }" aria-hidden="true"></i>
            {{ isScrapingActive ? 'Refreshing…' : 'Refresh reviews' }}
            <i class="fas fa-chevron-down refresh-chevron" aria-hidden="true"></i>
          </summary>
          <div class="refresh-panel">
            <label for="cutoff-date">Reviews since</label>
            <input type="date" id="cutoff-date" v-model="cutoffDate" :max="todayFormatted" class="date-input">
            <label class="compact-check">
              <input type="checkbox" v-model="enableAppleMusic">
              <span>Include Apple Music details</span>
            </label>
            <button @click="startScraping" class="btn btn-primary" :disabled="isScrapingActive">
              {{ isScrapingActive ? 'Refreshing…' : 'Scrape new reviews' }}
            </button>
          </div>
        </details>
      </div>

      <div class="collection-toolbar">
        <form class="album-search" role="search" @submit.prevent="submitSearch">
          <label for="album-search" class="visually-hidden">Search albums</label>
          <i class="fas fa-search search-icon" aria-hidden="true"></i>
          <input id="album-search" v-model="searchInput" type="search"
                 placeholder="Search bands or albums…" @input="handleSearchInput">
          <button v-if="searchInput || filters.search" type="button" class="clear-search"
                  aria-label="Clear search" title="Clear search" @click="clearSearch">
            <i class="fas fa-times" aria-hidden="true"></i>
          </button>
        </form>

        <div class="collection-filters">
          <label for="year" class="visually-hidden">Year</label>
          <select id="year" v-model="filters.year" @change="applyFilters">
            <option :value="null">All years</option>
            <option v-for="year in availableYears" :key="year" :value="year">{{ year }}</option>
          </select>
          <label for="min_rating" class="visually-hidden">Rating</label>
          <select id="min_rating" v-model="filters.min_rating" @change="applyFilters">
            <option :value="null">All ratings</option>
            <option :value="4.5">4.5+</option>
            <option :value="4.0">4.0+</option>
            <option :value="3.5">3.5+</option>
            <option :value="3.0">3.0+</option>
            <option :value="2.5">2.5+</option>
          </select>
          <label class="compact-check apple-filter" :class="{ 'is-active': filters.hasAppleMusic }">
            <input type="checkbox" v-model="filters.hasAppleMusic" @change="applyFilters">
            <span>Apple Music only</span>
          </label>
          <button class="reset-filters" @click="clearFilters"
                  :disabled="!searchInput && !filters.search && !filters.year && !filters.min_rating && !filters.hasAppleMusic && !filters.genre && !filters.review_source">
            Reset
          </button>
        </div>
      </div>
    </section>

    <div class="collection-meta">
      <p role="status">
        <template v-if="loading">Loading albums…</template>
        <template v-else-if="!error">
          <strong>{{ pagination.total.toLocaleString() }}</strong> {{ pagination.total === 1 ? 'album' : 'albums' }}<span v-if="filters.search"> matching “{{ filters.search }}”</span>
        </template>
      </p>
      <p class="sort-info">Latest reviews first</p>
    </div>

    <div v-if="loading && !albums.length" class="loading-container">
      <div class="spinner"></div>
      <p>Loading albums...</p>
    </div>
    
    <div v-else-if="error" class="error-message">
      {{ error }}
    </div>
    
    <div v-else-if="albums.length === 0" class="no-results">
      <p>No albums found. Try another band name or album title, or clear your filters.</p>
    </div>
    
    <div v-else class="albums-container">
      <div class="album-grid">
        <article v-for="album in uniqueAlbums" :key="album.id" class="album-card">
          <router-link :to="`/albums/${album.id}`" class="album-card-link">
            <div class="album-cover">
              <img :src="album.album_art_url || '/placeholder-album.jpg'"
                   :alt="`${album.band_name} — ${album.album_name}`" loading="lazy" decoding="async">
              <span v-if="album.avg_rating != null" class="album-score"
                    :class="{ 'album-score-high': album.avg_rating >= 4 }"
                    :aria-label="`Rated ${formatRating(album.avg_rating)} out of 5`">
                <i class="fas fa-star" aria-hidden="true"></i>
                <strong>{{ formatRating(album.avg_rating) }}</strong><span class="score-scale">/5</span>
              </span>
              <span v-else class="album-score album-score-unrated">Unrated</span>
              <span v-if="$root.recentlyAddedAlbumId === album.id" class="new-album-badge">New</span>
            </div>
            <div class="album-card-body">
              <h3 class="album-band" :title="album.band_name">{{ album.band_name }}</h3>
              <p class="album-title" :title="album.album_name">{{ album.album_name }}</p>
              <p class="album-genre" :title="album.genre || 'Genre unavailable'">{{ album.genre || 'Genre unavailable' }}</p>
            </div>
          </router-link>
          <div class="album-card-footer">
            <span class="album-date"
                  :title="`${getReviewDate(album) ? 'Reviewed' : 'Released'} ${formatDate(getReviewDate(album) || album.release_date)}`">
              <i class="far fa-calendar" aria-hidden="true"></i>
              {{ formatDate(getReviewDate(album) || album.release_date) }}
            </span>
            <div class="album-card-actions">
              <a v-if="album.apple_music_url" :href="album.apple_music_url" target="_blank"
                 rel="noopener noreferrer" class="album-action apple-music-link"
                 :aria-label="`Open ${album.album_name} in Apple Music`" title="Open in Apple Music">
                <i class="fab fa-apple" aria-hidden="true"></i>
              </a>
              <button class="album-action delete-album" title="Delete album"
                      :aria-label="`Delete ${album.band_name} — ${album.album_name}`" @click="confirmDelete(album)">
                <i class="far fa-trash-alt" aria-hidden="true"></i>
              </button>
            </div>
          </div>
        </article>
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
    const { fetchAlbums, nextPage, setFilters } = albumsStore
    const searchInput = ref(filters.value.search)
    let searchTimer

    const submitSearch = () => {
      clearTimeout(searchTimer)
      const search = searchInput.value.trim()
      if (search !== filters.value.search) return setFilters({ search })
    }

    const clearSearch = () => {
      clearTimeout(searchTimer)
      searchInput.value = ''
      return setFilters({ search: '' })
    }

    const handleSearchInput = (event) => {
      clearTimeout(searchTimer)
      if (event.isComposing) return
      if (!event.target.value.trim()) {
        submitSearch()
      } else {
        searchTimer = setTimeout(submitSearch, 250)
      }
    }

    const clearFilters = () => {
      clearTimeout(searchTimer)
      searchInput.value = ''
      return albumsStore.clearFilters()
    }

    onBeforeUnmount(() => clearTimeout(searchTimer))
    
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
      searchInput,
      submitSearch,
      clearSearch,
      handleSearchInput,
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
.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.collection-controls {
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 12px;
  background: var(--card-bg);
}

.collection-heading, .collection-title, .collection-toolbar, .collection-filters {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
}

.collection-heading {
  justify-content: space-between;
  margin-bottom: 0.875rem;
}

.collection-title { flex-wrap: wrap; }

.collection-title h1 {
  margin: 0;
  font-size: 1.5rem;
  line-height: 1.3;
  letter-spacing: -0.035em;
}

.rating-status {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.3rem 0.65rem;
  border: 1px solid var(--border-color);
  border-radius: 999px;
  font-size: 0.75rem;
  color: var(--light-text);
  white-space: nowrap;
}

.rating-status i { color: var(--accent-color); font-size: 0.65rem; }
.rating-status a { color: inherit; }
.rating-status strong { color: var(--text-color); font-weight: 600; }

.refresh-menu { position: relative; flex-shrink: 0; }
.refresh-menu summary {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-height: 38px;
  padding: 0.4rem 0.65rem;
  border-radius: 7px;
  font-size: 0.8rem;
  cursor: pointer;
  list-style: none;
  color: var(--light-text);
}
.refresh-menu summary::-webkit-details-marker { display: none; }
.refresh-menu summary:hover, .refresh-menu[open] summary { background: var(--input-bg); color: var(--text-color); }
.refresh-chevron { font-size: 0.6rem; }
.refresh-menu[open] .refresh-chevron { transform: rotate(180deg); }
.refresh-panel {
  position: absolute;
  top: calc(100% + 0.5rem);
  right: 0;
  z-index: 20;
  width: 280px;
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  background: var(--card-bg);
  box-shadow: 0 10px 35px rgba(0, 0, 0, 0.25);
}
.refresh-panel label { font-size: 0.8rem; margin-bottom: 0.5rem; }
.refresh-panel .date-input { margin-bottom: 0.875rem; }
.refresh-panel .compact-check { margin-bottom: 1rem; }
.refresh-panel .btn { width: 100%; font-size: 0.85rem; }

.album-search { position: relative; flex: 1 1 260px; min-width: 180px; }
.album-search input {
  width: 100%;
  height: 40px;
  margin: 0;
  padding: 0.5rem 2.5rem;
  border: 1px solid var(--input-border);
  border-radius: 8px;
  background: var(--input-bg);
  color: var(--input-text);
  font: inherit;
  font-size: 0.875rem;
}
.album-search input::-webkit-search-cancel-button { -webkit-appearance: none; }
.search-icon { position: absolute; top: 50%; left: 0.875rem; transform: translateY(-50%); font-size: 0.8rem; color: var(--light-text); pointer-events: none; }
.clear-search {
  position: absolute;
  right: 3px;
  top: 3px;
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--light-text);
  cursor: pointer;
}
.collection-filters { gap: 0.5rem; }
.collection-filters select {
  width: auto;
  height: 40px;
  margin: 0;
  padding: 0.4rem 0.65rem;
  border: 1px solid var(--input-border);
  border-radius: 8px;
  background: var(--input-bg);
  color: var(--input-text);
  font: inherit;
  font-size: 0.8rem;
}
.compact-check { display: inline-flex; align-items: center; gap: 0.5rem; margin: 0; cursor: pointer; }
.compact-check input { width: 15px; height: 15px; margin: 0; padding: 0; accent-color: var(--accent-color); flex-shrink: 0; }
.apple-filter { min-height: 40px; padding: 0.4rem 0.65rem; border: 1px solid var(--input-border); border-radius: 8px; font-size: 0.8rem; white-space: nowrap; }
.apple-filter.is-active { border-color: var(--accent-color); background: var(--input-bg); }
.reset-filters { height: 40px; padding: 0 0.65rem; background: transparent; border: 0; border-radius: 6px; color: var(--light-text); font: inherit; font-size: 0.8rem; cursor: pointer; }
.reset-filters:disabled { opacity: 0.35; cursor: default; }
.reset-filters:not(:disabled):hover, .clear-search:hover { background: var(--input-bg); color: var(--text-color); }
.collection-controls :is(input, select, button, summary, a):focus-visible { outline: 2px solid var(--accent-color); outline-offset: 3px; }

.collection-meta { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; padding: 0.75rem 0.1rem; color: var(--light-text); font-size: 0.75rem; }
.collection-meta p { margin: 0; overflow-wrap: anywhere; }
.collection-meta strong { font-weight: 500; color: var(--text-color); }
.sort-info { flex-shrink: 0; }

@media (max-width: 960px) {
  .collection-toolbar { flex-wrap: wrap; }
  .album-search { flex-basis: 100%; }
  .collection-filters { flex-wrap: wrap; width: 100%; }
  .reset-filters { margin-left: auto; }
}

@media (max-width: 600px) {
  .collection-controls { padding: 0.75rem; }
  .collection-heading { align-items: flex-start; }
  .collection-title { align-items: flex-start; flex-direction: column; gap: 0.375rem; }
  .collection-title h1 { font-size: 1.25rem; }
  .rating-status { padding: 0; border: 0; font-size: 0.7rem; }
  .refresh-menu summary { padding: 0.25rem; font-size: 0.75rem; }
  .refresh-panel { width: min(280px, calc(100vw - 56px)); }
  .collection-filters { gap: 0.375rem; }
  .collection-filters select { flex: 1; }
  .apple-filter { flex: 1 1 auto; justify-content: center; }
  .collection-meta { gap: 0.5rem; font-size: 0.7rem; }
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

.album-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(205px, 1fr));
  gap: 1rem;
  margin-bottom: 1rem;
}

.album-card {
  min-width: 0;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  overflow: hidden;
  transition: border-color 160ms ease;
}

.album-card:hover { border-color: var(--light-text); }
.album-card a { color: inherit; text-decoration: none; }
.album-card-link { display: block; }
.album-cover { position: relative; aspect-ratio: 1; background: var(--input-bg); overflow: hidden; }
.album-cover img { display: block; width: 100%; height: 100%; object-fit: cover; }

.album-score {
  position: absolute;
  top: 0.5rem;
  left: 0.5rem;
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.25rem 0.5rem;
  border-radius: 6px;
  background: #f8fafc;
  color: #17202c;
  font-size: 0.9rem;
  line-height: 1.4;
  font-variant-numeric: tabular-nums;
}
.album-score strong { font-weight: 750; }
.album-score i { font-size: 0.65rem; color: #64748b; }
.album-score-high i { color: #a65b00; }
.score-scale { font-size: 0.65rem; color: #526071; }
.album-score-unrated { font-size: 0.7rem; background: #20252d; color: #e2e8f0; }
.new-album-badge {
  position: absolute;
  top: 0.5rem;
  right: 0.5rem;
  padding: 0.25rem 0.5rem;
  border-radius: 6px;
  background: #20252d;
  color: #fff;
  font-size: 0.7rem;
  font-weight: 600;
}

.album-card-body { padding: 0.75rem 0.75rem 0.5rem; }
.album-band, .album-title, .album-genre { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.album-band { margin: 0 0 0.2rem; font-family: var(--font-sans); font-size: 0.95rem; font-weight: 650; line-height: 1.4; letter-spacing: -0.015em; }
.album-title { margin: 0 0 0.375rem; font-size: 0.85rem; line-height: 1.4; color: var(--text-color); }
.album-genre { margin: 0; font-size: 0.7rem; line-height: 1.4; color: var(--light-text); }
.album-card-footer { display: flex; align-items: center; justify-content: space-between; gap: 0.25rem; padding: 0.25rem 0.5rem 0.5rem 0.75rem; }
.album-date { display: inline-flex; align-items: center; gap: 0.3rem; font-size: 0.65rem; color: var(--light-text); white-space: nowrap; }
.album-card-actions { display: flex; align-items: center; gap: 0.125rem; }
.album-action { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; padding: 0; border: 0; border-radius: 5px; background: transparent; color: var(--light-text); font-size: 0.8rem; cursor: pointer; }
.album-card .apple-music-link { color: var(--light-text); }
.album-action:hover { background: var(--input-bg); color: var(--text-color); }
.delete-album:hover { color: var(--accent-color); }
.album-card :is(a, button):focus-visible { outline: 2px solid var(--accent-color); outline-offset: -3px; }

@media (max-width: 600px) {
  .album-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.625rem; }
  .album-card-body { padding: 0.625rem 0.625rem 0.375rem; }
  .album-band { font-size: 0.85rem; }
  .album-title { font-size: 0.8rem; }
  .album-card-footer { padding: 0 0.375rem 0.375rem 0.625rem; flex-wrap: wrap; }
  .album-card-actions { margin-left: auto; }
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


.light-theme .band-name,
.light-theme .date-added {
  color: rgba(0, 0, 0, 0.7);
}




.light-theme .date-input {
  background-color: white;
  border: 1px solid rgba(0, 0, 0, 0.2);
  color: rgba(0, 0, 0, 0.9);
}


.light-theme .year-filter {
  background-color: #f5f5f5;
  color: rgba(0, 0, 0, 0.85);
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
