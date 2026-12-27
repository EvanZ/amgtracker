import { defineStore } from 'pinia'
import { albumsApi } from '../services/api'

export const useAlbumsStore = defineStore('albums', {
  state: () => ({
    albums: [],
    currentAlbum: null,
    loading: false,
    error: null,
    albumsRequestId: 0,
    pagination: {
      page: 1,
      size: 20,
      total: 0,
      pages: 0
    },
    filters: {
      search: '',
      genre: null,
      year: null,
      review_source: null,
      hasAppleMusic: false,
      min_rating: null
    }
  }),
  
  getters: {
    getAlbumById: (state) => (id) => {
      return state.albums.find(album => album.id === id) || null
    },
    
    hasNextPage: (state) => {
      return state.pagination.page < state.pagination.pages
    },
    
    hasPreviousPage: (state) => {
      return state.pagination.page > 1
    }
  },
  
  actions: {
    async fetchAlbums() {
      const requestId = ++this.albumsRequestId
      this.loading = true
      this.error = null
      
      try {
        const { page, size } = this.pagination
        const { genre, year, review_source, hasAppleMusic, min_rating, search } = this.filters
        const filters = {}
        if (search?.trim()) filters.search = search.trim()
        
        if (genre) filters.genre = genre
        if (year) filters.year = year
        if (review_source) filters.review_source = review_source
        if (min_rating) filters.min_rating = min_rating
        
        // Always include hasAppleMusic if it's true, but not if it's false
        if (hasAppleMusic === true) {
          filters.hasAppleMusic = 'true'
          console.log('Adding hasAppleMusic=true filter')
        }
        
        console.log('Fetching albums with:', { page, size, filters })
        const response = await albumsApi.getAlbums(page, size, filters)
        // A previous search or page request must not replace newer results.
        if (requestId !== this.albumsRequestId) return
        console.log('API response:', response)
        
        // Ensure genre info is present in each album
        response.items.forEach(album => {
          console.log(`Album ${album.id} (${album.band_name} - ${album.album_name}):`, {
            genre: album.genre,
            hasReviews: !!album.reviews && album.reviews.length > 0,
            reviews: album.reviews
          })
          
          // Ensure genre is not undefined
          if (album.genre === undefined) {
            console.warn(`Missing genre for album ${album.id}`)
            album.genre = 'Unknown genre'
          }
          
          // Ensure reviews are properly structured
          if (album.reviews && album.reviews.length > 0) {
            album.reviews.forEach(review => {
              if (review.author === undefined) {
                console.warn(`Missing author for review in album ${album.id}`)
                review.author = 'Unknown author'
              }
            })
          }
        })
        
        // Check for duplicates in the response
        const albumIds = response.items.map(album => album.id)
        const duplicateCheck = {}
        const duplicates = []
        
        albumIds.forEach(id => {
          if (duplicateCheck[id]) {
            duplicateCheck[id]++
            duplicates.push(id)
          } else {
            duplicateCheck[id] = 1
          }
        })
        
        if (duplicates.length > 0) {
          console.warn('Duplicate albums in API response:', duplicates)
          console.warn('Albums with these IDs:', response.items.filter(album => duplicates.includes(album.id)))
        }
        
        // Update the store with the response data
        if (page > 1) {
          // For subsequent pages, append to existing albums
          console.log(`Albums store: Appending ${response.items.length} items to existing ${this.albums.length} items`)
          this.albums = [...this.albums, ...response.items]
        } else {
          // For the first page, replace existing albums
          console.log(`Albums store: Setting ${response.items.length} items (first page)`)
          this.albums = response.items
        }
        
        this.pagination = {
          page: response.page,
          size: response.size,
          total: response.total,
          pages: response.pages
        }
      } catch (error) {
        if (requestId !== this.albumsRequestId) return
        this.error = error.message || 'Failed to fetch albums'
        console.error('Error in fetchAlbums:', error)
        console.error('Error details:', {
          status: error.response?.status,
          statusText: error.response?.statusText,
          data: error.response?.data,
          message: error.message
        })
      } finally {
        if (requestId === this.albumsRequestId) this.loading = false
      }
    },
    
    async fetchAlbumDetails(albumId) {
      this.loading = true
      this.error = null
      
      try {
        const albumDetails = await albumsApi.getAlbumDetails(albumId)
        console.log('Album details response:', albumDetails)
        
        // Ensure genre is not undefined
        if (albumDetails.genre === undefined) {
          console.warn(`Missing genre for album ${albumId}`)
          albumDetails.genre = 'Unknown genre'
        }
        
        // Ensure reviews are properly structured
        if (albumDetails.reviews && albumDetails.reviews.length > 0) {
          albumDetails.reviews.forEach(review => {
            if (review.author === undefined) {
              console.warn(`Missing author for review in album ${albumId}`)
              review.author = 'Unknown author'
            }
          })
        }
        
        this.currentAlbum = albumDetails
        
        // Add or update this album in the main albums list
        this.addOrUpdateAlbum(albumDetails)
        
        return albumDetails
      } catch (error) {
        this.error = error.message || `Failed to fetch album ${albumId}`
        console.error('Error in fetchAlbumDetails:', error)
        throw error
      } finally {
        this.loading = false
      }
    },
    
    // Add or update an album in the list, optionally adding it to the top
    addOrUpdateAlbum(album, addToTop = true) {
      if (!album || !album.id) return
      
      // Check if the album already exists in our list
      const existingIndex = this.albums.findIndex(a => a.id === album.id)
      
      if (existingIndex >= 0) {
        // Update the existing album with new data
        this.albums[existingIndex] = { ...this.albums[existingIndex], ...album }
      } else {
        // Add the new album, either at the top or end of the list
        if (addToTop) {
          this.albums.unshift(album)
        } else {
          this.albums.push(album)
        }
        
        // Update total count in pagination
        this.pagination.total += 1
      }
    },
    
    async deleteAlbum(albumId) {
      this.loading = true
      this.error = null
      
      try {
        console.log(`Deleting album with ID ${albumId}`)
        const response = await albumsApi.deleteAlbum(albumId)
        
        // Remove the album from the local state if successful
        this.albums = this.albums.filter(album => album.id !== albumId)
        
        return response
      } catch (error) {
        this.error = error.message || `Failed to delete album ${albumId}`
        console.error('Error in deleteAlbum:', error)
        throw error
      } finally {
        this.loading = false
      }
    },
    
    setPage(page) {
      this.pagination.page = page
      this.fetchAlbums()
    },
    
    nextPage() {
      if (this.hasNextPage) {
        this.pagination.page++
        this.fetchAlbums()
      }
    },
    
    previousPage() {
      if (this.hasPreviousPage) {
        this.pagination.page--
        this.fetchAlbums()
      }
    },
    
    setFilters(filters) {
      this.filters = { ...this.filters, ...filters }
      this.pagination.page = 1  // Reset to first page when filters change
      this.albums = []
      return this.fetchAlbums()
    },
    
    clearFilters() {
      this.filters = {
        search: '',
        genre: null,
        year: null,
        review_source: null,
        hasAppleMusic: false,
        min_rating: null
      }
      this.pagination.page = 1
      this.albums = []
      return this.fetchAlbums()
    }
  }
})
