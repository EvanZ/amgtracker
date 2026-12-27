<template>
  <div class="music-actions" :aria-busy="busy">
    <p v-if="['idle','checking','authorizing','disconnecting'].includes(musicState)" class="connection-hint" role="status">Checking Apple Music connection…</p>
    <button v-else-if="!musicConnected" class="connect-action" :disabled="busy" @click="run(connectMusic)">Connect Apple Music to save this album <span aria-hidden="true">→</span></button>
    <div v-else class="library-actions">
      <button :disabled="busy" @click="run(addLibrary)"><span aria-hidden="true">＋</span> Add to library</button>
      <button :disabled="busy" @click="run(loadPlaylists)">Choose a playlist</button>
      <div v-if="playlists.length" class="playlist-picker">
        <label :for="`playlist-${albumId}`">Save to a playlist</label>
        <div class="playlist-controls">
          <select :id="`playlist-${albumId}`" v-model="selected"><option value="">Select playlist</option><option v-for="p in playlists" :key="p.id" :value="p.id">{{ p.attributes.name }}</option></select>
          <button :disabled="busy || !selected" @click="run(addPlaylist)">Add album</button>
        </div>
      </div>
    </div>
    <p v-if="message" class="action-message" role="status">{{ message }}</p>
  </div>
</template>
<script setup>
import { ref, watch } from 'vue'
import { musicConnected, musicState, musicRequest, connectMusic } from '../services/music'
const props=defineProps({albumId:{type:String,required:true}})
const playlists=ref([]),selected=ref(''),busy=ref(false),message=ref('')
watch(musicConnected, connected => { if (!connected) { playlists.value=[];selected.value='';message.value='' } })
async function run(fn){busy.value=true;message.value='';try{await fn()}catch(e){message.value=e.message}finally{busy.value=false}}
async function addLibrary(){message.value=(await musicRequest('POST','/library/add',{album_id:props.albumId})).message}
async function loadPlaylists(){playlists.value=(await musicRequest('GET','/playlists')).data || [];if(!playlists.value.length)message.value='No playlists found.'}
async function addPlaylist(){message.value=(await musicRequest('POST','/playlists/add',{album_id:props.albumId,playlist_id:selected.value})).message}
</script>
<style scoped>
.music-actions{margin-top:.65rem;min-width:0;font-family:var(--font-sans)}
.library-actions{display:flex;flex-wrap:wrap;gap:.6rem}
button{display:inline-flex;align-items:center;justify-content:center;gap:.4rem;min-height:44px;padding:.6rem .85rem;border:1px solid var(--border-color);border-radius:9px;background:var(--secondary-color);color:var(--text-color);font:500 .8rem var(--font-sans);line-height:1.5;cursor:pointer}
button:hover:not(:disabled){border-color:var(--text-muted)}button:disabled{opacity:.5;cursor:default}
button:focus-visible,select:focus-visible{outline:2px solid var(--accent-color);outline-offset:3px}
.connect-action{padding:.4rem 0;justify-content:flex-start;text-align:left;border:0;background:none;color:var(--light-text);font-size:.75rem}
.connection-hint,.action-message{font-size:.75rem;line-height:1.6;color:var(--light-text);margin:.5rem 0 0;overflow-wrap:anywhere}
.playlist-picker{flex-basis:100%;min-width:0;margin-top:.3rem}.playlist-picker label{font-size:.75rem;color:var(--light-text);margin-bottom:.4rem}
.playlist-controls{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.6rem}.playlist-controls select{width:100%;min-width:0;min-height:44px;margin:0;padding:.6rem;font:400 16px var(--font-sans);background:var(--input-bg);color:var(--text-color);border:1px solid var(--border-color);border-radius:9px}
@media(max-width:520px){.library-actions>button{flex:1;padding:.65rem .5rem;min-height:48px}.connect-action{width:100%;min-height:44px}.playlist-controls{grid-template-columns:minmax(0,1fr)}.playlist-controls button{min-height:48px}.action-message{font-size:.8rem}}
</style>
