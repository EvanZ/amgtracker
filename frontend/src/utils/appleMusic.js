import axios from 'axios';

/**
 * Add an album to an Apple Music playlist.
 * @param {string} playlistId - The ID of the target playlist
 * @param {string} albumId - The Apple Music ID of the album to add
 * @returns {Promise<Object>} Result object with success and message properties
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