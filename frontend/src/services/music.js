import { ref } from 'vue'
import api from './api'

export const adminSignedIn = ref(false)
export const musicConnected = ref(false)
export const musicState = ref('idle')
export const musicError = ref('')
export const musicPlaybackAlbumId = ref(null)
export const musicPlaybackState = ref('idle')
let music
let loading
let initializing
let restoring
let needsAuthorization = false
let developerTokenExpiresAt = 0

async function loadMusicKit() {
  if (window.MusicKit) return
  if (!loading) {
    loading = new Promise((resolve, reject) => {
      const script = document.createElement('script')
      const timeout = setTimeout(() => finish(new Error('Apple Music took too long to load. Please retry.')), 20000)
      function finish(error) {
        clearTimeout(timeout)
        script.onload = script.onerror = null
        if (error) { script.remove(); reject(error) } else resolve()
      }
      script.src = 'https://js-cdn.music.apple.com/musickit/v3/musickit.js'
      script.onload = () => finish(window.MusicKit ? null : new Error('Apple Music could not initialize. Please retry.'))
      script.onerror = () => finish(new Error('Apple Music could not load. Please retry.'))
      document.head.appendChild(script)
    }).catch(error => { loading = null; throw error })
  }
  await loading
}

function hasAuthorization() {
  return Boolean(music?.isAuthorized && music?.musicUserToken)
}

function explainError(error) {
  const reason = error.response?.headers?.['x-amg-auth-reason']
  if (reason === 'apple-user') {
    needsAuthorization = true
    musicConnected.value = false
    return error.response.data.detail
  }
  if (error.name === 'AUTHORIZATION_ERROR' || error.message === 'Unauthorized') {
    return 'Apple Music declined the connection request. Retry the Apple connection; if this continues, the Apple authorization setup needs checking.'
  }
  return error.response?.data?.detail || error.message || 'Apple Music is temporarily unavailable. Please retry.'
}

function failed(error) {
  const message = explainError(error)
  musicError.value = message
  musicState.value = needsAuthorization ? 'reauthorize' : 'error'
  return new Error(message)
}

async function initializeMusic() {
  if (music && Date.now() < developerTokenExpiresAt - 60000) return music
  if (!initializing) {
    initializing = (async () => {
      await loadMusicKit()
      const { data } = await api.get('/apple-music/developer-token')
      // Read expiry only to schedule renewal; Apple validates the token itself.
      const payload = data.developerToken.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
      const expiresAt = Number(JSON.parse(atob(payload)).exp) * 1000
      if (!Number.isFinite(expiresAt) || expiresAt <= Date.now()) throw new Error('Apple Music configuration has expired. Please retry.')
      const instance = await window.MusicKit.configure({
        developerToken: data.developerToken,
        app: { name: 'AMG Tracker', build: '2.0' },
      })
      music = instance
      developerTokenExpiresAt = expiresAt
      music.addEventListener(window.MusicKit.Events?.authorizationStatusDidChange || 'authorizationStatusDidChange', () => {
        if (music !== instance || musicState.value === 'authorizing' || musicState.value === 'disconnecting') return
        if (!hasAuthorization()) {
          musicConnected.value = false
          musicState.value = 'disconnected'
        } else {
          restoreMusic().catch(() => {})
        }
      })
      music.addEventListener(window.MusicKit.Events?.playbackStateDidChange || 'playbackStateDidChange', () => {
        if (music === instance && musicPlaybackAlbumId.value) {
          const playing = typeof music.isPlaying === 'boolean'
            ? music.isPlaying
            : music.playbackState === window.MusicKit.PlaybackStates?.playing
          musicPlaybackState.value = playing ? 'playing' : 'paused'
        }
      })
      return music
    })().finally(() => { initializing = null })
  }
  return initializing
}

// MusicKit owns persistent token storage. Restore it without opening consent,
// clearing credentials. Reconfigure only when its developer token needs renewal.
export function restoreMusic() {
  if (!restoring) {
    musicState.value = 'checking'
    restoring = (async () => {
      try {
        await initializeMusic()
        if (!hasAuthorization() || needsAuthorization) {
          musicConnected.value = false
          musicState.value = needsAuthorization ? 'reauthorize' : 'disconnected'
          return
        }
        await api.get('/apple-music/session', { headers: { 'Music-User-Token': music.musicUserToken } })
        musicConnected.value = true
        musicState.value = 'connected'
        musicError.value = ''
      } catch (error) {
        if (error.response?.headers?.['x-amg-auth-reason'] === 'apple-permission') {
          // A denied account check needs an explicit reconnect, not an endless retry
          // of the same saved token. Individual playlist permissions are separate.
          needsAuthorization = true
          musicConnected.value = false
        }
        throw failed(error)
      }
    })().finally(() => { restoring = null })
  }
  return restoring
}

export async function connectMusic() {
  musicError.value = ''
  try {
    await initializeMusic()
    if (hasAuthorization() && !needsAuthorization) return await restoreMusic()
    musicState.value = 'authorizing'
    // Only an explicit Reconnect action clears credentials rejected by Apple.
    if (needsAuthorization) await music.unauthorize()
    await music.authorize()
    needsAuthorization = false
    if (!hasAuthorization()) throw new Error('Apple Music authorization was not completed. Please try again.')
    await restoreMusic()
  } catch (error) {
    if (error.message === musicError.value) throw error
    throw failed(error)
  }
}

export async function disconnectMusic() {
  try {
    await initializeMusic()
    musicState.value = 'disconnecting'
    await music.unauthorize()
    musicConnected.value = false
    musicPlaybackAlbumId.value = null
    musicPlaybackState.value = 'idle'
    needsAuthorization = false
    musicState.value = 'disconnected'
    musicError.value = ''
  } catch (error) { throw failed(error) }
}

export async function playAlbum(albumId) {
  await initializeMusic()
  if (!hasAuthorization() || needsAuthorization) throw new Error('Connect Apple Music first.')
  try {
    await music.setQueue({ album: String(albumId) })
    await music.play()
    musicPlaybackAlbumId.value = String(albumId)
    musicPlaybackState.value = 'playing'
  } catch (error) { throw new Error(explainError(error)) }
}

export async function controlPlayback(action) {
  const methods = { play: 'play', pause: 'pause', next: 'skipToNextItem', previous: 'skipToPreviousItem' }
  if (!methods[action]) throw new Error('Unsupported playback action')
  await initializeMusic()
  if (!hasAuthorization() || needsAuthorization) throw new Error('Connect Apple Music first.')
  try {
    await music[methods[action]]()
    musicPlaybackState.value = action === 'pause' ? 'paused' : 'playing'
  } catch (error) { throw new Error(explainError(error)) }
}

export async function musicRequest(method, path, body) {
  try {
    await initializeMusic()
    if (!hasAuthorization() || needsAuthorization) throw new Error('Connect Apple Music first.')
    return (await api.request({method, url:'/apple-music'+path, data:body, headers:{'Music-User-Token':music.musicUserToken}})).data
  } catch (error) { throw failed(error) }
}
