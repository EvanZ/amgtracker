import axios from 'axios'

// Get API base URL from environment variable or use default
const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8080'

// Create axios instance with base URL and default config
export const api = axios.create({
  baseURL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
  }
})

// Add request interceptor for debugging
api.interceptors.request.use(config => {
  console.log('DEBUG Request:', {
    method: config.method,
    url: config.url,
    baseURL: config.baseURL,
    headers: config.headers,
    params: config.params,
    data: config.data
  });
  return config;
}, error => {
  console.error('DEBUG Request Error:', error);
  return Promise.reject(error);
});

// Add response interceptor for debugging
api.interceptors.response.use(response => {
  console.log('DEBUG Response:', {
    status: response.status,
    statusText: response.statusText,
    headers: response.headers,
    data: response.data
  });
  return response;
}, error => {
  console.error('DEBUG Response Error:', error);
  return Promise.reject(error);
});

// API methods for albums
export const albumsApi = {
  // Get paginated list of albums with optional filters
  getAlbums: async (page = 1, size = 20, filters = {}) => {
    try {
      console.log(`API Request: GET /albums with params:`, { page, size, ...filters })
      
      // Ensure boolean values are correctly sent
      const params = { page, size }
      
      // Add filter parameters
      Object.entries(filters).forEach(([key, value]) => {
        // Check for null/undefined values - don't send these
        if (value !== null && value !== undefined) {
          console.log(`Adding parameter ${key} with value ${value} (type: ${typeof value})`)
          params[key] = value
        }
      })
      
      console.log("Final request parameters:", params)
      const response = await api.get('/albums', { params })
      
      // More detailed logging of the exact response structure
      console.log('=== DETAILED API RESPONSE LOG ===');
      console.log('Raw response data:', JSON.stringify(response.data, null, 2));
      
      if (response.data && response.data.items && response.data.items.length > 0) {
        const firstAlbum = response.data.items[0];
        console.log('First album sample:', {
          id: firstAlbum.id,
          band_name: firstAlbum.band_name,
          album_name: firstAlbum.album_name,
          genre: firstAlbum.genre,
          genre_type: typeof firstAlbum.genre
        });
        
        if (firstAlbum.reviews && firstAlbum.reviews.length > 0) {
          const firstReview = firstAlbum.reviews[0];
          console.log('First review sample:', {
            source: firstReview.source,
            author: firstReview.author,
            author_type: typeof firstReview.author,
            review_date: firstReview.review_date
          });
          
          // Log the exact review structure
          console.log('First review full structure:', JSON.stringify(firstReview, null, 2));
        } else {
          console.log('No reviews found in first album');
        }
      }
      
      // Process the response to ensure data integrity
      if (response.data && response.data.items) {
        response.data.items = response.data.items.map(album => {
          // Fix genre issues
          if (album.genre === null || album.genre === undefined) {
            console.warn(`API returned null/undefined genre for album ${album.id}`);
            album.genre = 'Unknown genre';
          } else if (album.genre === "was in its prime while incorporating their newer") {
            // Fix specific issue with malformed genre text
            console.warn(`API returned malformed genre for album ${album.id}`);
            if (album.band_name === "Cradle of Filth") {
              album.genre = "Symphonic Black Metal";
            } else {
              album.genre = "Unknown genre";
            }
          }
          
          // Fix author issues
          if (album.reviews && album.reviews.length > 0) {
            album.reviews = album.reviews.map(review => {
              if (review.author === null || review.author === undefined) {
                console.warn(`API returned null author for review in album ${album.id}`);
                
                // Set a generic placeholder
                review.author = `${review.source} Staff`;
              } else if (review.author === "Unknown") {
                // For any "Unknown" authors, use a generic placeholder
                review.author = `${review.source} Staff`;
              }
              return review;
            });
          }
          
          return album;
        });
      }
      
      return response.data;
    } catch (error) {
      console.error('Error fetching albums:', error)
      console.error('Error details:', {
        status: error.response?.status,
        statusText: error.response?.statusText, 
        data: error.response?.data,
        config: {
          url: error.config?.url,
          params: error.config?.params,
          headers: error.config?.headers
        }
      })
      throw error
    }
  },
  
  // Get details for a specific album
  getAlbumDetails: async (albumId) => {
    try {
      const response = await api.get(`/albums/${albumId}`)
      
      // Detailed logging for album details
      console.log('=== DETAILED ALBUM DETAILS LOG ===');
      console.log('Album details raw data:', JSON.stringify(response.data, null, 2));
      
      // Check for Apple Music data
      console.log('Apple Music data check:');
      console.log('  apple_music_id present:', !!response.data.apple_music_id);
      console.log('  apple_music_id value:', response.data.apple_music_id);
      console.log('  embed_code present:', !!response.data.embed_code);
      if (response.data.embed_code) {
        console.log('  embed_code length:', response.data.embed_code.length);
      }
      
      // Process the response to ensure data integrity
      if (response.data) {
        // Fix genre issues
        if (response.data.genre === null || response.data.genre === undefined) {
          console.warn(`API returned null/undefined genre for album ${albumId}`);
          response.data.genre = 'Unknown genre';
        } else if (response.data.genre === "was in its prime while incorporating their newer") {
          // Fix specific issue with malformed genre text
          console.warn(`API returned malformed genre for album ${albumId}`);
          if (response.data.band_name === "Cradle of Filth") {
            response.data.genre = "Symphonic Black Metal";
          } else {
            response.data.genre = "Unknown genre";
          }
        }
        
        // Fix author issues
        if (response.data.reviews && response.data.reviews.length > 0) {
          response.data.reviews = response.data.reviews.map(review => {
            if (review.author === null || review.author === undefined) {
              console.warn(`API returned null author for review in album ${albumId}`);
              
              // Set a generic placeholder
              review.author = `${review.source} Staff`;
            } else if (review.author === "Unknown") {
              // For any "Unknown" authors, use a generic placeholder
              review.author = `${review.source} Staff`;
            }
            return review;
          });
        }
      }
      
      return response.data;
    } catch (error) {
      console.error(`Error fetching album ${albumId}:`, error)
      throw error
    }
  },
  
  // Get score safety (days since last 4.0+ rating)
  getScoreSafety: async () => {
    try {
      const response = await api.get('/score-safety')
      return response.data
    } catch (error) {
      console.error('Error fetching score safety:', error)
      return { days: null, last_high_rating: null }
    }
  },
  
  // Delete an album
  deleteAlbum: async (albumId) => {
    try {
      console.log(`API Request: DELETE /albums/${albumId}`)
      const response = await api.delete(`/albums/${albumId}`)
      console.log('Delete album response:', response.data)
      return response.data
    } catch (error) {
      console.error(`Error deleting album ${albumId}:`, error)
      
      // Log detailed error information
      if (error.response) {
        console.error('Error response:', error.response.data)
        console.error('Error status:', error.response.status)
      } else if (error.request) {
        console.error('Error request:', error.request)
      } else {
        console.error('Error message:', error.message)
      }
      
      throw error
    }
  }
}

// API methods for Apple Music integration
export const appleMusicApi = {
  // Check Apple Music integration status
  getStatus: async () => {
    try {
      const response = await api.get('/apple-music/status')
      return response.data
    } catch (error) {
      console.error('Error checking Apple Music status:', error)
      throw error
    }
  },
  
  // Get playlists
  getPlaylists: async () => {
    try {
      const response = await api.get('/apple-music/playlists')
      return response.data
    } catch (error) {
      console.error('Error fetching playlists:', error)
      throw error
    }
  },
  
  // Test API connection and get user playlists
  testApi: async () => {
    try {
      console.log('Testing Apple Music API connection...')
      const response = await api.get('/apple-music/test')
      console.log('Apple Music API test response:', response.data)
      return response.data
    } catch (error) {
      console.error('Error testing Apple Music API:', error)
      throw error
    }
  }
}

// API methods for scraper
export const scraperApi = {
  // Start scraping process
  startScraping: async (cutoffDate, appleMusic = true) => {
    try {
      console.log(`DEBUG: Starting scraper API call with cutoff date: ${cutoffDate}, Apple Music: ${appleMusic}`)
      console.log(`DEBUG: API base URL: ${api.defaults.baseURL}`)
      
      // Log the full request URL and body
      const requestUrl = `${api.defaults.baseURL}/scrape`
      const requestBody = { cutoff_date: cutoffDate, apple_music: appleMusic }
      console.log(`DEBUG: Full request URL: ${requestUrl}`)
      console.log(`DEBUG: Request body:`, requestBody)
      
      const response = await api.post('/scrape', { cutoff_date: cutoffDate, apple_music: appleMusic })
      
      // Log the response
      console.log(`DEBUG: Scraper API response:`, response.data)
      return response.data
    } catch (error) {
      console.error('Error starting scraper:', error)
      
      // Add more detailed error logging
      if (error.response) {
        console.error('ERROR: Response data:', error.response.data)
        console.error('ERROR: Response status:', error.response.status)
        console.error('ERROR: Response headers:', error.response.headers)
      } else if (error.request) {
        console.error('ERROR: No response received:', error.request)
      } else {
        console.error('ERROR: Error setting up request:', error.message)
      }
      
      throw error
    }
  }
}

// API methods for filters
export const filtersApi = {
  // Get all review sources
  getReviewSources: async () => {
    try {
      const response = await api.get('/review-sources')
      return response.data.sources
    } catch (error) {
      console.error('Error fetching review sources:', error)
      throw error
    }
  }
}

// Export default API instance for custom requests
export default api 
