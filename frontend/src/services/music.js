import { ref } from 'vue'
import api from './api'
export const ownerSignedIn = ref(false)
export const musicConnected = ref(false)
let music
let loading
async function loadMusicKit() {
  if (window.MusicKit) return
  if (!loading) loading = new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = 'https://js-cdn.music.apple.com/musickit/v3/musickit.js'
    script.onload = resolve
    script.onerror = () => { loading = null; reject(new Error('Apple Music could not load. Please retry.')) }
    document.head.appendChild(script)
  })
  await loading
}
export async function connectMusic() {
  await loadMusicKit()
  const { data } = await api.get('/apple-music/developer-token')
  music = await window.MusicKit.configure({developerToken:data.developerToken,app:{name:'AMG Tracker',build:'2.0'}})
  await music.authorize()
  musicConnected.value = music.isAuthorized
}
export async function disconnectMusic() {
  if (music) await music.unauthorize()
  musicConnected.value = false
}
export async function musicRequest(method, path, body) {
  if (!music?.isAuthorized) { musicConnected.value=false; throw new Error('Connect Apple Music first.') }
  try {
    return (await api.request({method,url:'/apple-music'+path,data:body,headers:{'Music-User-Token':music.musicUserToken}})).data
  } catch (error) {
    if (error.response?.status === 401) musicConnected.value=false
    throw new Error(error.response?.data?.detail || 'Apple Music could not complete the request.')
  }
}
