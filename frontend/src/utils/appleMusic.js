import axios from 'axios';

/**
 * Get all playlists for the authenticated user
 * @returns {Promise<Array>} Array of playlist objects
 */
export const getPlaylists = async () => {
  try {
    const response = await axios.get('/api/apple-music/playlists');
    return response.data || [];
  } catch (error) {
    console.error('Error fetching playlists:', error);
    throw error;
  }
};

/**
 * Add an album to a playlist
 * @param {string} playlistId - The ID of the playlist to add to
 * @param {string} albumId - The Apple Music ID of the album to add
 * @returns {Promise<Object>} Response from the API
 */
export const addAlbumToPlaylist = async (playlistId, albumId) => {
  try {
    const response = await axios.post('/api/apple-music/playlists/add', {
      playlist_id: playlistId,
      album_id: albumId
    });
    return response.data;
  } catch (error) {
    console.error('Error adding album to playlist:', error);
    throw error;
  }
}; 