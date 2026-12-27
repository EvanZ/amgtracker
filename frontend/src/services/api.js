import axios from 'axios'
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || '/api', timeout: 30000 })
export const albumsApi = {
  getAlbums: async (page=1,size=20,filters={}) => (await api.get('/albums',{params:{page,size,...filters}})).data,
  getAlbumDetails: async id => (await api.get(`/albums/${id}`)).data,
  getScoreSafety: async () => (await api.get('/score-safety')).data,
  deleteAlbum: async id => (await api.delete(`/albums/${id}`)).data,
}
export const appleMusicApi = {
  getStatus: async () => (await api.get('/apple-music/status')).data,
  getPlaylists: async () => (await api.get('/apple-music/playlists')).data,
  testApi: async () => (await api.get('/apple-music/test')).data,
}
export const scraperApi = { startScraping: async () => (await api.post('/scrape',{})).data }
export const filtersApi = { getReviewSources: async () => (await api.get('/review-sources')).data.sources }
export default api
