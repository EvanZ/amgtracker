<template>
  <section class="account-panel" aria-label="Catalog status and account">
    <span v-if="status" :class="{ failure: !status.success }" role="status">{{ status.message }} <small v-if="status.at">{{ new Date(status.at).toLocaleString() }}</small></span>
    <div class="controls">
      <span v-if="musicPending" role="status">{{ musicState === 'authorizing' ? 'Connecting Apple Music…' : 'Checking Apple Music…' }}</span>
      <template v-else-if="musicConnected">
        <span role="status">Apple Music connected</span>
        <button :disabled="busy" @click="act(disconnectMusic)">Disconnect Apple Music</button>
      </template>
      <button v-else :disabled="busy" @click="act(connectMusic)">{{ musicState === 'reauthorize' ? 'Reconnect Apple Music' : musicState === 'error' ? 'Retry Apple Music' : 'Connect Apple Music' }}</button>
      <span v-if="adminChecking">Checking admin sign-in…</span>
      <button v-else-if="!adminSignedIn" @click="showLogin = !showLogin">Admin sign in</button>
      <template v-else>
        <button :disabled="busy" @click="act(update)">Check for new reviews</button>
        <button :disabled="busy" @click="act(logout)">Admin sign out</button>
      </template>
    </div>
    <form v-if="showLogin && !adminSignedIn" @submit.prevent="act(login)">
      <label>Admin password <input v-model="password" type="password" autocomplete="current-password" required /></label>
      <button :disabled="busy">Sign in</button>
      <small>This browser will remember your sign-in.</small>
    </form>
    <p v-if="message || musicError" role="status">{{ message || musicError }}</p>
  </section>
</template>
<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import api from '../services/api'
import { adminSignedIn, musicConnected, musicState, musicError, restoreMusic, connectMusic, disconnectMusic } from '../services/music'
const status=ref(null), showLogin=ref(false), password=ref(''), busy=ref(false), message=ref('')
const adminChecking=ref(true)
const musicPending=computed(()=>['idle','checking','authorizing','disconnecting'].includes(musicState.value))
let timer
async function restoreConnection() {
  await restoreMusic().catch(()=>{})
}
function onFocus() {
  if (!['authorizing','disconnecting'].includes(musicState.value)) restoreConnection()
}
async function refresh() {
  try {
    const previous=status.value
    status.value=(await api.get('/operations/status')).data
    if (previous?.at && status.value.success && previous.at !== status.value.at) document.dispatchEvent(new CustomEvent('scraping:finished',{detail:{success:true}}))
  } catch { status.value={success:false,message:'Update status is temporarily unavailable.'} }
}
async function act(fn) {
  busy.value=true;message.value=''
  try { await fn() } catch(error) { message.value=error.response?.data?.detail || error.message || 'Please retry.' }
  finally { busy.value=false }
}
async function login() {
  await api.post('/auth/login',{password:password.value})
  password.value='';adminSignedIn.value=true;showLogin.value=false
}
async function logout() { await api.post('/auth/logout');adminSignedIn.value=false;message.value='' }
async function update() { const { data }=await api.post('/scrape',{});message.value=data.status }
onMounted(async()=>{
  restoreConnection()
  window.addEventListener('focus',onFocus)
  try { adminSignedIn.value=(await api.get('/auth/status')).data.authenticated } catch { adminSignedIn.value=false }
  adminChecking.value=false
  await refresh();timer=setInterval(refresh,60000)
})
onUnmounted(()=>{clearInterval(timer);window.removeEventListener('focus',onFocus)})
</script>
<style scoped>
.account-panel{padding:.7rem 1rem;border-bottom:1px solid #555;font-size:.85rem;display:flex;gap:.7rem;flex-wrap:wrap;align-items:center}.controls{display:flex;gap:.5rem;margin-left:auto;flex-wrap:wrap;max-width:100%}button,input{font:inherit;padding:.35rem .6rem;border:1px solid #777;border-radius:4px}button{cursor:pointer;background:transparent;color:inherit}.failure{color:#e88}small{opacity:.65;margin-left:.4rem}form{display:flex;gap:.5rem;flex-wrap:wrap}p{width:100%;margin:0}
</style>
