<template>
  <div class="albums-view">
    <h1>Metal Albums</h1>
    <p class="sort-info">Albums are sorted by most recent review date</p>
    
    <div class="filters">
      
      <div class="filter-group">
        <label for="year">Year</label>
        <select id="year" v-model="filters.year" @change="applyFilters">
          <option :value="null">All Years</option>
          <option v-for="year in availableYears" :key="year" :value="year">{{ year }}</option>
        </select>
      </div>
      
      <div class="filter-group apple-music-filter">
        <label class="checkbox-label">
          <input type="checkbox" v-model="filters.hasAppleMusic" @change="applyFilters">
          <span class="checkbox-text">Show only albums with Apple Music</span>
        </label>
      </div>
      
      <button @click="clearFilters" class="btn btn-secondary">
        <i class="fas fa-times"></i> Clear Filters
      </button>
    </div>
    
    <div v-if="loading" class="loading">
      <i class="fas fa-spinner fa-spin"></i> Loading albums...
    </div>
    
    <div v-else-if="error" class="error">
      <p>{{ error }}</p>
      <button @click="fetchAlbums" class="btn btn-primary">Try Again</button>
    </div>
    
    <div v-else-if="albums.length === 0" class="no-results">
      <p>No albums found. Try changing your filters or scrape new albums.</p>
      <button @click="startScraping" class="btn btn-primary">
        <i class="fas fa-sync-alt"></i> Scrape New Albums
      </button>
    </div>
    
    <div v-else>
      <div class="grid">
        <div v-for="album in uniqueAlbums" :key="album.id" class="card" @click="logAlbumData(album)">
          <router-link :to="`/albums/${album.id}`">
            <div class="card-image">
              <img :src="album.album_art_url || '/placeholder-album.jpg'" :alt="`${album.band_name} - ${album.album_name}`">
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
              <p class="genre">
                {{ album.genre || 'Genre unavailable' }} 
                <span v-if="!album.genre" style="color:red;">(missing)</span>
                <span v-if="album.genre && album.genre.includes('Unknown genre')" style="color:orange;">(placeholder)</span>
              </p>
              <div class="card-footer">
                <p v-if="album.avg_rating" class="rating">
                  {{ formatRating(album.avg_rating) }}
                </p>
              </div>
              <p class="song-count">{{ album.song_count }} tracks</p>
            </div>
          </router-link>
        </div>
      </div>
      
      <div class="pagination">
        <button 
          @click="previousPage" 
          class="btn btn-secondary" 
          :disabled="!hasPreviousPage"
        >
          <i class="fas fa-chevron-left"></i> Previous
        </button>
        
        <span class="page-info">
          Page {{ pagination.page }} of {{ pagination.pages }}
        </span>
        
        <button 
          @click="nextPage" 
          class="btn btn-secondary" 
          :disabled="!hasNextPage"
        >
          Next <i class="fas fa-chevron-right"></i>
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { useAlbumsStore } from '../store/albums'
import { storeToRefs } from 'pinia'
import { scraperApi, filtersApi } from '../services/api'
import { format } from 'date-fns'

export default {
  name: 'AlbumsView',
  setup() {
    const albumsStore = useAlbumsStore()
    const { albums, loading, error, pagination, filters } = storeToRefs(albumsStore)
    const { fetchAlbums, nextPage, previousPage, setFilters, clearFilters } = albumsStore
    
    const isLoading = ref(false)
    const reviewSources = ref([])
    
    const hasNextPage = computed(() => {
      return pagination.value.page < pagination.value.pages
    })
    
    const hasPreviousPage = computed(() => {
      return pagination.value.page > 1
    })
    
    const availableYears = computed(() => {
      const currentYear = new Date().getFullYear()
      const years = []
      for (let year = currentYear; year >= currentYear - 5; year--) {
        years.push(year)
      }
      return years
    })
    
    const formatDate = (dateString) => {
      try {
        const date = new Date(dateString)
        return format(date, 'MMM d, yyyy')
      } catch (e) {
        return dateString
      }
    }
    
    const formatRating = (rating) => {
      return rating ? rating.toFixed(1) : 'N/A'
    }
    
    const getReviewSources = (album) => {
      if (album.reviews && album.reviews.length > 0) {
        // Get unique sources
        const sources = [...new Set(album.reviews.map(review => review.source))]
        return sources.join(', ')
      }
      return null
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
    
    const applyFilters = () => {
      albumsStore.setFilters({ ...filters.value })
    }
    
    const startScraping = async () => {
      isLoading.value = true
      try {
        await scraperApi.startScraping()
        setTimeout(() => {
          fetchAlbums()
          isLoading.value = false
        }, 3000)
      } catch (error) {
        console.error('Error starting scraper:', error)
        isLoading.value = false
      }
    }
    
    const loadReviewSources = async () => {
      try {
        reviewSources.value = await filtersApi.getReviewSources()
      } catch (error) {
        console.error('Error loading review sources:', error)
      }
    }
    
    // Add a computed property to ensure unique albums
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
    
    const logAlbumData = (album) => {
      console.log('Album clicked:', album)
      console.log('Album genre:', album.genre)
      console.log('Album reviews:', album.reviews)
      if (album.reviews?.length > 0) {
        console.log('First review author:', album.reviews[0].author)
      }
    }
    
    onMounted(() => {
      fetchAlbums()
      loadReviewSources()

      // Debugging: Check for duplicate albums and data structure
      setTimeout(() => {
        console.log('Albums data structure:', albums.value[0])
        console.log('First album genre:', albums.value[0]?.genre)
        console.log('First album reviews:', albums.value[0]?.reviews)
        if (albums.value[0]?.reviews?.length > 0) {
          console.log('First review author:', albums.value[0]?.reviews[0]?.author)
        }
      }, 1000)
      
      // Debugging: Check for duplicate albums
      console.log('Albums:', albums.value)
      const albumIds = albums.value.map(album => album.id)
      const uniqueIds = [...new Set(albumIds)]
      console.log('Total albums:', albums.value.length)
      console.log('Unique album IDs:', uniqueIds.length)
      if (albums.value.length !== uniqueIds.length) {
        console.warn('Duplicate albums detected!')
        const countById = {}
        albumIds.forEach(id => {
          countById[id] = (countById[id] || 0) + 1
        })
        const duplicates = Object.entries(countById)
          .filter(([id, count]) => count > 1)
          .map(([id, count]) => ({ id, count }))
        console.warn('Duplicate album IDs:', duplicates)
      }
    })
    
    // Add a watcher to log when albums or uniqueAlbums change
    const watchAlbums = () => {
      console.log(`Albums changed: ${albums.value.length} total, ${uniqueAlbums.value.length} unique`);
      if (albums.value.length !== uniqueAlbums.value.length) {
        console.log('Deduplication removed', albums.value.length - uniqueAlbums.value.length, 'duplicates');
        
        // Look for album with name "Hymns In Dissonance"
        const hymnsAlbum = albums.value.filter(a => a.album_name.includes('Hymns In Dissonance'));
        if (hymnsAlbum.length > 0) {
          console.log('Found', hymnsAlbum.length, 'instances of "Hymns In Dissonance"');
          hymnsAlbum.forEach((album, i) => {
            console.log(`  Instance ${i+1}: ID ${album.id}, Band ${album.band_name}`);
          });
        }
      }
    };
    
    // Watch for changes in both arrays
    watch(() => albums.value, watchAlbums, { immediate: true });
    watch(() => uniqueAlbums.value, () => console.log('uniqueAlbums changed'), { immediate: true });
    
    return {
      albums,
      uniqueAlbums,
      loading,
      error,
      pagination,
      filters,
      hasNextPage,
      hasPreviousPage,
      availableYears,
      reviewSources,
      nextPage,
      previousPage,
      applyFilters,
      clearFilters,
      formatDate,
      formatRating,
      getReviewSources,
      getReviewDate,
      startScraping,
      isLoading,
      logAlbumData,
      getAuthorName
    }
  }
}
</script>

<style scoped>
h1 {
  font-family: 'Cinzel', serif;
  margin-bottom: 0.5rem;
  text-align: center;
}

.sort-info {
  text-align: center;
  margin-bottom: 1.5rem;
  color: var(--light-text);
  font-style: italic;
  font-size: 0.9rem;
}

.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  margin-bottom: 2rem;
  padding: 1rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
  align-items: flex-end;
}

.filter-group {
  flex: 1;
  min-width: 200px;
}

.loading, .error, .no-results {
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

.band-name {
  font-weight: 500;
}

.album-name {
  font-weight: 500;
  margin-bottom: 0.5rem;
  color: var(--text-color);
}

.date-section {
  margin: 0.5rem 0;
  padding: 0.25rem 0;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.review-date, .release-date, .genre, .song-count {
  font-size: 0.9rem;
  color: var(--light-text);
  margin-bottom: 0.25rem;
  display: block;
}

.review-date {
  color: var(--accent-color);
  font-weight: 500;
}

.review-date i, .release-date i {
  margin-right: 0.25rem;
}

.genre {
  color: var(--accent-color);
  font-weight: 500;
}

.review-source {
  font-size: 0.85rem;
  color: var(--light-text);
  font-style: italic;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 0.5rem;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  margin-top: 2rem;
  gap: 1rem;
}

.page-info {
  padding: 0.5rem 1rem;
  background-color: var(--secondary-color);
  border-radius: 4px;
}

@media (max-width: 768px) {
  .filters {
    flex-direction: column;
    align-items: stretch;
  }
  
  .filter-group {
    min-width: 100%;
  }
}

.checkbox-label {
  display: flex;
  align-items: center;
  cursor: pointer;
}

.checkbox-label input[type="checkbox"] {
  margin-right: 0.5rem;
  width: auto;
  margin-bottom: 0;
}

.checkbox-text {
  font-weight: 500;
  color: var(--text-color);
}

.apple-music-filter {
  display: flex;
  align-items: center;
}
</style> 