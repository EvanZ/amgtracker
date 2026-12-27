<template>
  <div class="music-actions">
    <p v-if="['idle','checking','authorizing'].includes(musicState)">Checking Apple Music connection…</p>
    <p v-else-if="!musicConnected">Connect Apple Music above to use your library and playlists.</p>
    <template v-else>
      <button :disabled="busy" @click="run(addLibrary)">Add album to library</button>
      <button :disabled="busy" @click="run(loadPlaylists)">Choose a playlist</button>
      <template v-if="playlists.length">
        <select v-model="selected" aria-label="Apple Music playlist"><option value="">Select playlist</option><option v-for="p in playlists" :key="p.id" :value="p.id">{{ p.attributes.name }}</option></select>
        <button :disabled="busy || !selected" @click="run(addPlaylist)">Add album to playlist</button>
      </template>
    </template>
    <p v-if="message" role="status">{{ message }}</p>
  </div>
</template>
<script setup>
import { ref, watch } from 'vue'
import { musicConnected, musicState, musicRequest } from '../services/music'
const props=defineProps({albumId:{type:String,required:true}})
const playlists=ref([]),selected=ref(''),busy=ref(false),message=ref('')
watch(musicConnected, connected => { if (!connected) { playlists.value=[];selected.value='';message.value='' } })
async function run(fn){busy.value=true;message.value='';try{await fn()}catch(e){message.value=e.message}finally{busy.value=false}}
async function addLibrary(){message.value=(await musicRequest('POST','/library/add',{album_id:props.albumId})).message}
async function loadPlaylists(){playlists.value=(await musicRequest('GET','/playlists')).data || [];if(!playlists.value.length)message.value='No playlists found.'}
async function addPlaylist(){message.value=(await musicRequest('POST','/playlists/add',{album_id:props.albumId,playlist_id:selected.value})).message}
</script>
<style scoped>
.music-actions{margin:1rem 0;font-size:.85rem}button,select{margin:.25rem;padding:.4rem;font:inherit;border:1px solid #777;border-radius:4px}button{background:transparent;color:inherit;cursor:pointer}
</style>
