<template>
  <article class="album-detail" :aria-busy="loading">
    <router-link to="/" class="back-link"><font-awesome-icon icon="chevron-left" /> All albums</router-link>

    <div v-if="loading" class="detail-state" role="status">
      <div class="skeleton-cover"></div><p>Loading album details…</p>
    </div>
    <div v-else-if="error || !album" class="detail-state" role="alert">
      <font-awesome-icon icon="music" class="state-icon" />
      <h1>{{ error ? 'Couldn’t load this album' : 'Album not found' }}</h1>
      <p>{{ error ? 'Please try again in a moment.' : 'This album may have been removed from the catalog.' }}</p>
      <button v-if="error" class="detail-button" @click="fetchAlbum">Try again</button>
    </div>

    <template v-else>
      <section class="album-hero" aria-labelledby="album-title">
        <div class="cover-frame">
          <img v-if="album.album_art_url && !artFailed" :src="album.album_art_url" :alt="`${album.album_name} album artwork`" class="detail-cover" fetchpriority="high" @error="artFailed = true" />
          <div v-else class="cover-placeholder" role="img" aria-label="Album artwork unavailable"><font-awesome-icon icon="music" /></div>
        </div>
        <div class="hero-copy">
          <p class="eyebrow">Album<span v-if="releaseYear"> · {{ releaseYear }}</span></p>
          <h1 id="album-title" class="album-title">{{ album.album_name }}</h1>
          <p class="artist-name">{{ album.band_name }}</p>
          <div v-if="genreNames.length" class="genre-tags" aria-label="Genres"><span v-for="genre in genreNames" :key="genre">{{ genre }}</span></div>
          <div class="album-facts">
            <div v-if="averageRating !== null" class="score" :aria-label="`Average review rating ${averageRating} out of 5`">
              <font-awesome-icon icon="star" /><strong>{{ averageRating }}</strong><span>/ 5</span>
            </div>
            <span v-if="trackCount">{{ trackCount }} tracks</span>
            <span v-if="runtime">{{ runtime }}</span>
          </div>
        </div>
        <div class="hero-actions">
          <div class="external-actions">
            <a v-if="appleUrl" :href="appleUrl" target="_blank" rel="noopener noreferrer" class="detail-button apple-link"><font-awesome-icon :icon="['fab', 'apple']" /> Open in Apple Music <span aria-hidden="true">↗</span></a>
            <a v-if="album.bandcamp_url" :href="album.bandcamp_url" target="_blank" rel="noopener noreferrer" class="detail-button">Bandcamp <span aria-hidden="true">↗</span></a>
          </div>
          <MusicActions v-if="album.apple_music_id" :key="album.id" :album-id="String(album.apple_music_id)" />
        </div>
      </section>

      <nav class="section-nav" aria-label="Album sections">
        <a v-if="reviews.length" href="#album-reviews">Reviews <span>{{ reviews.length }}</span></a>
        <a v-if="songs.length" href="#album-tracks">Tracks <span>{{ songs.length }}</span></a>
        <a v-if="relatedAlbums.length" href="#artist-albums">More by {{ album.band_name }}</a>
        <a href="#album-about">About</a>
      </nav>

      <div class="detail-columns">
        <div class="main-sections">
          <section v-if="reviews.length" id="album-reviews" class="detail-section" aria-labelledby="reviews-heading">
            <div class="section-heading"><h2 id="reviews-heading">The reviews</h2><span>{{ reviews.length === 1 ? '1 review' : `${reviews.length} reviews` }}</span></div>
            <article v-for="review in reviews" :key="review.id" class="review-card">
              <div class="review-header">
                <div><p class="review-source">{{ review.source || 'Review' }}</p><p class="review-byline">{{ authorName(review.author) }}<span v-if="review.review_date"> · {{ formatDate(review.review_date) }}</span></p></div>
                <span v-if="review.rating !== null && review.rating !== undefined" class="review-score">{{ Number(review.rating).toFixed(1) }}<small>/5</small></span>
              </div>
              <p v-if="review.text" :id="`review-text-${review.id}`" class="review-excerpt" :class="{ collapsed: review.text.length > 300 && !expandedReviews[review.id] }">{{ review.text }}</p>
              <p v-else class="muted">Read the original review for the full write-up.</p>
              <div class="review-actions">
                <button v-if="review.text.length > 300" class="text-action" :aria-expanded="Boolean(expandedReviews[review.id])" :aria-controls="`review-text-${review.id}`" @click="expandedReviews[review.id] = !expandedReviews[review.id]">{{ expandedReviews[review.id] ? 'Show less' : 'Read more' }} <span aria-hidden="true">{{ expandedReviews[review.id] ? '−' : '+' }}</span></button>
                <a v-if="review.review_url" :href="review.review_url" target="_blank" rel="noopener noreferrer" class="text-action">Original review <span aria-hidden="true">↗</span></a>
              </div>
            </article>
          </section>

          <section v-if="songs.length" id="album-tracks" class="detail-section" aria-labelledby="tracks-heading">
            <div class="section-heading"><h2 id="tracks-heading">Track list</h2><span v-if="runtime">{{ runtime }}</span></div>
            <div class="track-card">
              <template v-for="disc in discs" :key="disc.number">
                <h3 v-if="discs.length > 1" class="disc-heading">Disc {{ disc.number }}</h3>
                <ol class="track-list" :aria-label="`Disc ${disc.number} tracks`">
                  <li v-for="(song, index) in disc.songs" :key="song.id">
                    <span class="track-number" aria-hidden="true">{{ song.track_number || index + 1 }}</span>
                    <span class="track-title">{{ song.title }}</span>
                    <span class="track-duration">{{ formatDuration(song.duration) }}</span>
                  </li>
                </ol>
              </template>
            </div>
          </section>

          <section v-if="relatedAlbums.length" id="artist-albums" class="detail-section" aria-labelledby="artist-albums-heading">
            <div class="section-heading"><h2 id="artist-albums-heading">More recent albums by {{ album.band_name }}</h2><span>Apple Music catalog</span></div>
            <div class="related-albums">
              <a v-for="release in relatedAlbums" :key="release.id" :href="release.url" target="_blank" rel="noopener noreferrer" class="related-album">
                <img v-if="release.artwork_url" :src="release.artwork_url" :alt="`${release.name} artwork`" loading="lazy" />
                <span v-else class="related-placeholder"><font-awesome-icon icon="music" /></span>
                <span class="related-copy"><strong>{{ release.name }}</strong><small>{{ release.release_date?.slice(0,4) || 'Date unavailable' }}</small></span>
                <span aria-hidden="true">↗</span>
              </a>
            </div>
          </section>
        </div>

        <aside class="side-sections">
          <section id="album-about" class="detail-section about-card" aria-labelledby="about-heading">
            <h2 id="about-heading">About this album</h2>
            <dl>
              <div v-if="album.release_date"><dt>Released</dt><dd>{{ formatDate(album.release_date) }}</dd></div>
              <div v-if="album.record_label"><dt>Label</dt><dd>{{ album.record_label }}</dd></div>
              <div v-if="genreNames.length"><dt>Genre</dt><dd>{{ genreNames.join(' · ') }}</dd></div>
              <div v-if="trackCount"><dt>Length</dt><dd>{{ trackCount }} tracks<span v-if="runtime"> · {{ runtime }}</span></dd></div>
            </dl>
            <p v-if="album.copyright" class="copyright">{{ album.copyright }}</p>
          </section>
          <details v-if="album.apple_music_id" class="player-panel" @toggle="playerOpen = $event.target.open">
            <summary><font-awesome-icon :icon="['fab', 'apple']" /> Apple Music player <span class="player-chevron" aria-hidden="true">⌄</span></summary>
            <iframe v-if="playerOpen" :src="`https://embed.music.apple.com/us/album/${album.apple_music_id}`" title="Apple Music album player" loading="lazy" allow="encrypted-media; fullscreen" sandbox="allow-forms allow-popups allow-popups-to-escape-sandbox allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation"></iframe>
          </details>
          <details class="video-panel" @toggle="$event.target.open && fetchVideo()">
            <summary>Watch on YouTube <span class="player-chevron" aria-hidden="true">⌄</span></summary>
            <div class="video-body">
              <p v-if="videoLoading" role="status">Finding a video…</p>
              <iframe v-if="videoUrl" :src="videoUrl" :title="`YouTube video for ${album.band_name} — ${album.album_name}`" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>
              <p v-else-if="videoChecked">{{ videoError ? 'Video lookup is temporarily unavailable.' : 'No video was found for this album.' }}</p>
              <a :href="youtubeSearchUrl" target="_blank" rel="noopener noreferrer">Search YouTube <span aria-hidden="true">↗</span></a>
            </div>
          </details>
        </aside>
      </div>
    </template>
  </article>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { FontAwesomeIcon } from '@fortawesome/vue-fontawesome'
import { useRoute } from 'vue-router'
import { storeToRefs } from 'pinia'
import { format, parseISO } from 'date-fns'
import { useAlbumsStore } from '../store/albums'
import MusicActions from '../components/MusicActions.vue'
import { getYoutubeEmbedUrl } from '../utils/youtube'
import api from '../services/api'

const route = useRoute()
const store = useAlbumsStore()
const { currentAlbum: album, loading, error } = storeToRefs(store)
const artFailed = ref(false), playerOpen = ref(false), expandedReviews = ref({})
const videoUrl = ref(null), videoLoading = ref(false), videoChecked = ref(false), videoError = ref(false)
const relatedAlbums = ref([])
let videoRequestId = 0
let relatedRequestId = 0
const songs = computed(() => album.value?.songs || [])
const reviews = computed(() => (album.value?.reviews || []).map(review => ({ ...review, text: reviewText(review.review_text) })))
const genreNames = computed(() => [...new Set((album.value?.genres?.length ? album.value.genres.map(genre => genre.name) : (album.value?.genre || '').split(',')).map(name => name?.trim()).filter(name => name && !['Music', 'Unknown genre'].includes(name)))])
const releaseYear = computed(() => album.value?.release_date?.slice(0, 4))
const trackCount = computed(() => songs.value.length || album.value?.track_count)
const runtime = computed(() => {
  const milliseconds = Number(album.value?.total_runtime) || songs.value.reduce((total, song) => total + (Number(song.duration) || 0), 0)
  if (!milliseconds) return ''
  const minutes = Math.round(milliseconds / 60000)
  return minutes >= 60 ? `${Math.floor(minutes / 60)} hr ${minutes % 60} min` : `${minutes} min`
})
const appleUrl = computed(() => album.value?.apple_music_url || (album.value?.apple_music_id ? `https://music.apple.com/album/${album.value.apple_music_id}` : null))
const youtubeSearchUrl = computed(() => `https://www.youtube.com/results?search_query=${encodeURIComponent(`${album.value?.band_name || ''} ${album.value?.album_name || ''} official`)}`)
const averageRating = computed(() => {
  const ratings = reviews.value.filter(review => review.rating !== null && review.rating !== undefined).map(review => Number(review.rating)).filter(Number.isFinite)
  return ratings.length ? (ratings.reduce((total, rating) => total + rating, 0) / ratings.length).toFixed(1) : null
})
const discs = computed(() => {
  const grouped = new Map()
  for (const song of songs.value) {
    const number = song.disc_number || 1
    if (!grouped.has(number)) grouped.set(number, [])
    grouped.get(number).push(song)
  }
  return [...grouped].sort(([a], [b]) => a - b).map(([number, tracks]) => ({ number, songs: tracks }))
})
function reviewText(value) {
  // Parse imported markup in an inert template, then render only plain text.
  const template = document.createElement('template')
  template.innerHTML = (value || '').replace(/<br\s*\/?\s*>|<\/p>/gi, '\n\n')
  template.content.querySelectorAll('script, style, iframe, object').forEach(node => node.remove())
  return (template.content.textContent || '').trim()
}
function authorName(author) {
  return (typeof author === 'string' ? author : author?.name || author?.full_name) || 'Unknown author'
}
function formatDate(value) {
  try { return format(parseISO(value), 'MMM d, yyyy') } catch { return value }
}
function formatDuration(value) {
  const seconds = Math.floor(Number(value) / 1000)
  return seconds > 0 ? `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}` : '—'
}
async function fetchAlbum() {
  artFailed.value = false; playerOpen.value = false; expandedReviews.value = {}
  videoRequestId++; videoUrl.value = null; videoLoading.value = false; videoChecked.value = false; videoError.value = false
  const relatedRequest = ++relatedRequestId; relatedAlbums.value = []
  const id = Number(route.params.id)
  if (!Number.isInteger(id) || id <= 0) { store.currentAlbum = null; store.error = null; return }
  try {
    const details = await store.fetchAlbumDetails(id)
    if (details.apple_music_id) {
      api.get(`/albums/${id}/more-by-artist`).then(({data}) => {
        if (relatedRequest === relatedRequestId) relatedAlbums.value = data.items || []
      }).catch(() => { /* The album detail stays usable if Apple catalog lookup fails. */ })
    }
  } catch { /* The store provides the inline error state. */ }
}
async function fetchVideo() {
  if (videoLoading.value || videoChecked.value || !album.value?.id) return
  const requestId = ++videoRequestId
  videoLoading.value = true
  try {
    const url = await getYoutubeEmbedUrl(album.value.id)
    if (requestId === videoRequestId) videoUrl.value = url
  } catch {
    if (requestId === videoRequestId) videoError.value = true
  } finally {
    if (requestId === videoRequestId) { videoLoading.value = false; videoChecked.value = true }
  }
}
watch(() => route.params.id, fetchAlbum, { immediate: true })
</script>

<style scoped>
.album-detail{width:100%;max-width:1120px;min-width:0;margin:0 auto 2rem;color:var(--text-color)}
.album-detail *{min-width:0}
.back-link{display:inline-flex;align-items:center;gap:.6rem;min-height:44px;margin-bottom:1rem;color:var(--light-text);font-size:.875rem;text-decoration:none}
.back-link:hover{color:var(--text-color)}
.album-hero{display:grid;grid-template-columns:minmax(0,260px) minmax(0,1fr);gap:1.5rem 2rem;padding:1.75rem;border:1px solid var(--border-color);border-radius:20px;background:linear-gradient(125deg,rgba(230,57,70,.075),transparent 65%),var(--card-bg)}
.cover-frame{grid-row:1 / 3;align-self:start;aspect-ratio:1;border-radius:12px;overflow:hidden;background:var(--secondary-color);box-shadow:0 12px 30px #0003}
.detail-cover{display:block;width:100%;height:100%;object-fit:cover}
.cover-placeholder{height:100%;display:grid;place-items:center;font-size:3rem;color:var(--light-text)}
.hero-copy{align-self:center;overflow-wrap:anywhere}
.eyebrow{font-size:.7rem;letter-spacing:.14em;text-transform:uppercase;color:var(--light-text);font-weight:650;margin:0 0 .65rem}
.album-title{font-size:clamp(1.6rem,3.4vw,2.75rem);line-height:1.13;letter-spacing:-.045em;margin:0 0 .55rem;text-wrap:balance}
.artist-name{font-size:clamp(1rem,2vw,1.3rem);color:var(--light-text);margin:0 0 1rem;line-height:1.4}
.genre-tags{display:flex;flex-wrap:wrap;gap:.4rem;margin-bottom:1rem}
.genre-tags span{font-size:.7rem;border:1px solid var(--border-color);border-radius:6px;padding:.2rem .55rem;line-height:1.5;color:var(--light-text)}
.album-facts{display:flex;align-items:center;flex-wrap:wrap;gap:.6rem 1rem;color:var(--light-text);font-size:.8rem}
.score{display:flex;align-items:center;gap:.35rem;color:var(--text-color)}
.score svg{font-size:.8rem;color:var(--accent-color)}
.score strong{font-size:1.3rem;line-height:1}.score>span{font-size:.75rem;color:var(--light-text)}
.hero-actions{align-self:end}.external-actions{display:flex;flex-wrap:wrap;gap:.6rem}
.detail-button{display:inline-flex;align-items:center;justify-content:center;gap:.6rem;min-height:46px;padding:.65rem 1rem;border:1px solid var(--border-color);border-radius:10px;color:var(--text-color);background:var(--secondary-color);font:600 .85rem var(--font-sans);text-decoration:none;line-height:1.4;text-align:center}
.apple-link{color:#fff;background:#ce2e3c;border-color:transparent}.apple-link:hover{background:#b92431;color:#fff}.detail-button>svg{font-size:1.15rem}
.section-nav{position:sticky;top:0;z-index:5;display:flex;gap:.4rem;padding:.7rem 0;margin:.75rem 0 1rem;background:var(--bg-color);border-bottom:1px solid var(--border-color)}
.section-nav a{display:inline-flex;align-items:center;justify-content:center;gap:.5rem;min-height:44px;padding:.5rem 1rem;border-radius:8px;color:var(--text-color);font-size:.85rem;font-weight:600;text-decoration:none}.section-nav a:hover{background:var(--card-bg)}
.section-nav span{font-size:.7rem;color:var(--light-text);font-variant-numeric:tabular-nums}
.detail-columns{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,290px);gap:1.5rem}
.main-sections,.side-sections{display:flex;flex-direction:column;gap:1.5rem}.detail-section{scroll-margin-top:80px}
.section-heading{display:flex;align-items:center;justify-content:space-between;gap:1rem;margin-bottom:.9rem}
.detail-section h2{font-size:1.1rem;letter-spacing:-.025em;margin:0;line-height:1.4}
.section-heading>span{font-size:.75rem;color:var(--light-text);white-space:nowrap}
.review-card,.track-card,.about-card,.player-panel,.video-panel{background:var(--card-bg);border:1px solid var(--border-color);border-radius:14px}
.review-card{padding:1.25rem}.review-card+.review-card{margin-top:.85rem}.review-header{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;margin-bottom:1rem}
.review-source{font-size:.85rem;font-weight:650;margin:0 0 .3rem}.review-byline{font-size:.75rem;color:var(--light-text);margin:0;line-height:1.6;overflow-wrap:anywhere}
.review-score{display:inline-flex;align-items:baseline;gap:.2rem;flex-shrink:0;padding:.4rem .65rem;border:1px solid rgba(230,57,70,.3);border-radius:8px;font-size:1.1rem;font-weight:700;line-height:1.3;background:rgba(230,57,70,.07)}.review-score small{font-size:.65rem;font-weight:400;color:var(--light-text)}
.review-excerpt{font-size:1rem;line-height:1.8;color:var(--text-color);white-space:pre-line;overflow-wrap:anywhere;margin:0}.review-excerpt.collapsed{display:-webkit-box;-webkit-line-clamp:6;-webkit-box-orient:vertical;overflow:hidden}
.review-actions{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.25rem 1rem;margin-top:.6rem}.text-action{display:inline-flex;align-items:center;gap:.5rem;min-height:44px;padding:.3rem 0;background:none;border:0;color:var(--text-color);font:600 .8rem var(--font-sans);text-decoration:none;border-radius:4px}.text-action:hover{color:var(--accent-color)}
.track-list{list-style:none;margin:0;padding:.3rem 1rem}.track-list li{display:grid;grid-template-columns:1.5rem minmax(0,1fr) auto;gap:.75rem;align-items:center;min-height:52px;padding:.8rem 0;border-bottom:1px solid var(--border-color);font-size:.85rem}.track-list li:last-child{border-bottom:0}
.track-number,.track-duration{font-variant-numeric:tabular-nums;color:var(--light-text);font-size:.75rem}.track-number{text-align:center}.track-title{overflow-wrap:anywhere;line-height:1.5}.track-duration{white-space:nowrap}.disc-heading{font-size:.8rem;color:var(--light-text);padding:1rem 1rem 0;margin:0}
.related-albums{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem}.related-album{display:flex;align-items:center;gap:.75rem;min-height:72px;padding:.5rem;border:1px solid var(--border-color);border-radius:10px;background:var(--card-bg);color:var(--text-color);text-decoration:none}.related-album:hover{border-color:var(--accent-color)}.related-album img,.related-placeholder{width:56px;height:56px;flex:none;border-radius:6px;object-fit:cover;background:var(--secondary-color)}.related-placeholder{display:grid;place-items:center;color:var(--light-text)}.related-copy{display:flex;flex:1;flex-direction:column;gap:.25rem;min-width:0}.related-copy strong{font-size:.8rem;line-height:1.35;overflow-wrap:anywhere}.related-copy small{font-size:.7rem;color:var(--light-text)}
.about-card{padding:1.25rem}.about-card dl{margin-top:1.2rem}.about-card dl>div+div{margin-top:1rem}.about-card dt{font-size:.7rem;color:var(--light-text);margin-bottom:.25rem}.about-card dd{font-size:.8rem;line-height:1.65;overflow-wrap:anywhere;margin:0}.copyright{font-size:.65rem;color:var(--light-text);line-height:1.6;margin:1.5rem 0 0;overflow-wrap:anywhere}
.player-panel{overflow:hidden}.player-panel summary{display:flex;align-items:center;gap:.6rem;min-height:56px;padding:1rem;font-size:.8rem;font-weight:600;cursor:pointer;list-style:none}.player-panel summary::-webkit-details-marker{display:none}.player-chevron{margin-left:auto}.player-panel[open] .player-chevron{transform:rotate(180deg)}.player-panel iframe{display:block;width:100%;height:450px;border:0}.video-body p{font-size:.75rem;color:var(--light-text);line-height:1.5}
.video-panel{overflow:hidden}.video-panel summary{display:flex;align-items:center;min-height:56px;padding:1rem;font-size:.8rem;font-weight:600;cursor:pointer;list-style:none}.video-panel summary::-webkit-details-marker{display:none}.player-chevron{margin-left:auto}.video-panel[open] .player-chevron{transform:rotate(180deg)}.video-body{padding:0 1rem 1rem}.video-body iframe{display:block;width:100%;aspect-ratio:16/9;border:0;border-radius:8px}.video-body a{display:inline-block;min-height:44px;padding:.75rem 0;color:var(--text-color);font-size:.8rem}
.detail-state{text-align:center;border:1px solid var(--border-color);border-radius:16px;background:var(--card-bg);padding:3rem 1.5rem}.detail-state h1{font-size:1.5rem}.detail-state p{color:var(--light-text);margin:1rem 0}.state-icon{font-size:2rem;margin-bottom:1rem}.skeleton-cover{width:100px;height:100px;border-radius:12px;background:var(--secondary-color);margin:auto}.muted{color:var(--light-text);font-size:.85rem}
a:focus-visible,button:focus-visible,summary:focus-visible{outline:2px solid var(--accent-color);outline-offset:4px}
@media(max-width:800px){.album-hero{grid-template-columns:minmax(0,180px) minmax(0,1fr);gap:1.25rem;padding:1.25rem}.cover-frame{grid-row:auto}.hero-actions{grid-column:1 / -1}.detail-columns{grid-template-columns:minmax(0,1fr)}.side-sections{display:grid;grid-template-columns:1fr 1fr;align-items:start}}
@media(max-width:520px){.back-link{margin-bottom:.65rem}.album-hero{grid-template-columns:104px minmax(0,1fr);gap:1rem;padding:1rem;border-radius:16px}.cover-frame{border-radius:8px}.eyebrow{font-size:.6rem;margin-bottom:.4rem}.album-title{font-size:1.55rem;letter-spacing:-.035em}.artist-name{font-size:.85rem;margin-bottom:.65rem}.genre-tags{display:none}.album-facts{font-size:.7rem;gap:.6rem}.score strong{font-size:1.1rem}.score svg{font-size:.65rem}.score>span{font-size:.65rem}.external-actions{display:grid;grid-template-columns:1fr}.detail-button{width:100%;min-height:48px}.section-nav{margin-top:.5rem;margin-bottom:1rem;gap:0;overflow-x:auto}.section-nav a{flex:none;padding:.5rem;font-size:.8rem}.review-card{padding:1rem}.review-excerpt{font-size:.95rem;line-height:1.8}.review-excerpt.collapsed{-webkit-line-clamp:5}.detail-columns,.main-sections,.side-sections{gap:1.25rem}.side-sections{display:flex;align-items:stretch}.track-list{padding:.2rem .85rem}.track-list li{gap:.5rem}.section-heading{margin-bottom:.7rem}.related-albums{grid-template-columns:1fr}.about-card dl{display:grid;grid-template-columns:1fr 1fr;gap:1rem}.about-card dl>div+div{margin-top:0}}
@media(max-width:350px){.album-hero{grid-template-columns:82px minmax(0,1fr);padding:.85rem;gap:.85rem}.album-title{font-size:1.35rem}.album-facts{gap:.4rem}.review-actions{gap:.25rem .6rem}}
</style>
