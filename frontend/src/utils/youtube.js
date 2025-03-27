import axios from 'axios'

/**
 * Get a YouTube embed URL for a band name and album name
 * @param {string} bandName - The band name to search for
 * @param {string} albumName - The album name to search for
 * @returns {Promise<string|null>} - The YouTube embed URL or null if not found
 */
export const getYoutubeEmbedUrl = async (bandName, albumName) => {
  try {
    const response = await axios.post('/api/youtube/search', {
      band_name: bandName,
      album_name: albumName
    })
    
    if (response.data && response.data.success && response.data.embed_url) {
      return response.data.embed_url
    }
    return null
  } catch (error) {
    console.error('Error getting YouTube video:', error)
    return null
  }
} 