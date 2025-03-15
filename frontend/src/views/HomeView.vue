<template>
  <div class="home">
    <div class="hero">
      <h1>Discover the Best New Metal Albums</h1>
      <p>Stay updated with the latest and greatest releases across all metal genres</p>
      
      <div class="actions">
        <div class="date-filter">
          <label for="cutoff-date">Scrape reviews from:</label>
          <input 
            type="date" 
            id="cutoff-date" 
            v-model="cutoffDate"
            :max="todayFormatted"
            class="date-input"
          >
        </div>
        <button @click="startScraping" class="btn btn-primary" :disabled="isLoading">
          <i class="fas fa-sync-alt" :class="{ 'fa-spin': isLoading }"></i>
          {{ isLoading ? 'Scraping...' : 'Scrape New Reviews' }}
        </button>
        <router-link to="/albums" class="btn btn-secondary">
          <i class="fas fa-list"></i> Browse Albums
        </router-link>
      </div>
    </div>
    
    <div class="featured-section" v-if="recentAlbums.length > 0">
      <h2>Recently Added Albums</h2>
      <div class="grid">
        <div v-for="album in recentAlbums" :key="album.id" class="card">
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
              <p v-if="album.genre" class="genre">{{ album.genre }}</p>
              <div class="card-footer">
                <p v-if="album.avg_rating" class="rating">
                  {{ formatRating(album.avg_rating) }}
                </p>
              </div>
            </div>
          </router-link>
        </div>
      </div>
      
      <div class="text-center mt-2">
        <router-link to="/albums" class="btn btn-secondary">View All Albums</router-link>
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
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import { albumsApi, scraperApi } from '../services/api'

export default {
  name: 'HomeView',
  setup() {
    const recentAlbums = ref([])
    const isLoading = ref(false)
    const cutoffDate = ref(getDefaultDate())
    
    // Format today's date for the max attribute of the date input
    const todayFormatted = computed(() => {
      const today = new Date()
      return formatDateForInput(today)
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
    
    const fetchRecentAlbums = async () => {
      try {
        const response = await albumsApi.getAlbums(1, 6)
        recentAlbums.value = response.items
        console.log('Recent albums:', recentAlbums.value)
      } catch (error) {
        console.error('Error fetching recent albums:', error)
      }
    }
    
    const startScraping = async () => {
      isLoading.value = true
      try {
        // Add detailed logging
        console.log("Starting scrape operation with cutoff date:", cutoffDate.value)
        
        // Try using fetch directly instead of the API service
        console.log("Using fetch directly to call /scrape endpoint")
        const response = await fetch('/scrape', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify({ cutoff_date: cutoffDate.value })
        })
        
        console.log("Direct fetch response status:", response.status)
        const data = await response.json()
        console.log("Direct fetch response data:", data)
        
        // Show an alert to the user
        alert(`Scraping started! Cutoff date: ${cutoffDate.value}`)
        
        // Fetch recent albums after a delay (to give the scraper time to work)
        setTimeout(() => {
          console.log("Fetching recent albums after scrape...")
          fetchRecentAlbums()
          isLoading.value = false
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
    
    const formatDate = (dateString) => {
      if (!dateString) return 'Unknown date'
      
      try {
        const date = new Date(dateString)
        return new Intl.DateTimeFormat('en-US', {
          month: 'short',
          day: 'numeric',
          year: 'numeric'
        }).format(date)
      } catch (e) {
        return dateString
      }
    }
    
    onMounted(() => {
      fetchRecentAlbums()
    })
    
    return {
      recentAlbums,
      isLoading,
      cutoffDate,
      todayFormatted,
      startScraping,
      formatRating,
      getReviewSources,
      getReviewDate,
      formatDate
    }
  }
}
</script>

<style scoped>
.hero {
  text-align: center;
  padding: 3rem 1rem;
  margin-bottom: 2rem;
  background-color: var(--secondary-color);
  border-radius: 8px;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
}

.hero h1 {
  font-family: 'Cinzel', serif;
  font-size: 2.5rem;
  margin-bottom: 1rem;
  text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.5);
}

.hero p {
  font-size: 1.2rem;
  max-width: 600px;
  margin: 0 auto 2rem;
  color: var(--light-text);
}

.actions {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  justify-content: center;
  align-items: center;
}

.date-filter {
  display: flex;
  align-items: center;
  margin-bottom: 1rem;
  justify-content: center;
}

.date-filter label {
  margin-right: 0.5rem;
  font-weight: bold;
  color: var(--light-text);
}

.date-input {
  padding: 0.5rem;
  border: 1px solid #444;
  border-radius: 4px;
  background-color: #222;
  color: var(--light-text);
}

.featured-section, .about-section {
  margin-bottom: 3rem;
}

.featured-section h2, .about-section h2 {
  font-family: 'Cinzel', serif;
  margin-bottom: 1.5rem;
  text-align: center;
}

.genre {
  color: var(--light-text);
  font-size: 0.9rem;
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

.about-section {
  background-color: var(--secondary-color);
  padding: 2rem;
  border-radius: 8px;
}

.about-section p, .about-section ul {
  margin-bottom: 1rem;
}

.about-section ul {
  padding-left: 1.5rem;
}

.about-section li {
  margin-bottom: 0.5rem;
}

@media (min-width: 576px) {
  .actions {
    flex-direction: row;
    flex-wrap: wrap;
  }
  
  .date-filter {
    margin-bottom: 0;
  }
}

@media (max-width: 768px) {
  .hero h1 {
    font-size: 1.8rem;
  }
  
  .hero p {
    font-size: 1rem;
  }
}

.date-section {
  margin: 0.5rem 0;
  padding: 0.25rem 0;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.review-date, .release-date {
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
</style> 