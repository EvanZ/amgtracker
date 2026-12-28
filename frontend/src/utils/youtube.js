import axios from 'axios'

export async function getYoutubeEmbedUrl(albumId) {
  const { data } = await axios.get(`/api/albums/${encodeURIComponent(albumId)}/youtube`)
  return data.embed_url || null
}
