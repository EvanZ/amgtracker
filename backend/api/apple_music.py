"""Server-side developer signing; personal authorization stays in the browser."""
import os
import threading
import time
from pathlib import Path
import jwt
import requests


class AppleMusicClient:
    def __init__(self):
        self.team_id=os.getenv('APPLE_MUSIC_TEAM_ID')
        self.key_id=os.getenv('APPLE_MUSIC_KEY_ID')
        self.private_key_path=os.getenv('APPLE_MUSIC_PRIVATE_KEY')
        self._token=None;self._expires=0;self._lock=threading.Lock()

    def is_configured(self):
        return bool(self.team_id and self.key_id and self.private_key_path and Path(self.private_key_path).is_file())

    @property
    def developer_token(self):
        if not self.is_configured():return None
        with self._lock:
            if time.time() >= self._expires-300:
                now=int(time.time());self._expires=now+3600
                self._token=jwt.encode({'iss':self.team_id,'iat':now-10,'exp':self._expires},Path(self.private_key_path).read_text(),algorithm='ES256',headers={'kid':self.key_id})
            return self._token

    def request(self,path,*,user_token=None,method='GET',params=None,payload=None):
        if not self.developer_token:raise RuntimeError('Apple Music is not configured')
        headers={'Authorization':'Bearer '+self.developer_token}
        if user_token:headers['Music-User-Token']=user_token
        response=requests.request(method,'https://api.music.apple.com/v1/'+path,headers=headers,params=params,json=payload,timeout=(10,30))
        if response.status_code == 401:
            self._expires=0;headers['Authorization']='Bearer '+self.developer_token
            response=requests.request(method,'https://api.music.apple.com/v1/'+path,headers=headers,params=params,json=payload,timeout=(10,30))
        if response.status_code >= 400:
            # Do not include upstream response bodies, headers, tokens, or URLs in logs.
            raise AppleMusicError(response.status_code)
        return response.json() if response.content else {}

    def search_album(self,artist,album_name):
        if not self.is_configured():return None
        result=self.request('catalog/us/search',params={'term':artist+' '+album_name,'types':'albums','limit':10})
        def normal(value):return ''.join(c for c in value.casefold() if c.isalnum())
        for album in result.get('results',{}).get('albums',{}).get('data',[]):
            attrs=album['attributes']
            if normal(attrs['artistName']) == normal(artist) and normal(attrs['name']) == normal(album_name):
                return {'id':album['id']}
        return None

    def get_album_details(self,album_id):
        result=self.request('catalog/us/albums/'+str(album_id),params={'include':'artists,tracks'})
        if not result.get('data'):return None
        album=result['data'][0];attrs=album['attributes'];relationships=album.get('relationships',{})
        tracks=[]
        track_data=relationships.get('tracks',{})
        while True:
            for track in track_data.get('data',[]):
                a=track['attributes']
                tracks.append({'title':a.get('name'),'artist_name':a.get('artistName'),'track_number':a.get('trackNumber'),'disc_number':a.get('discNumber',1),'duration':a.get('durationInMillis'),'apple_music_id':track['id'],'preview_url':(a.get('previews') or [{}])[0].get('url')})
            next_path=track_data.get('next')
            if not next_path:break
            if not next_path.startswith('/v1/'):raise RuntimeError('Unexpected Apple pagination path')
            track_data=self.request(next_path[4:])
        artwork=attrs.get('artwork',{}).get('url','').replace('{w}','600').replace('{h}','600') or None
        artists=relationships.get('artists',{}).get('data',[])
        return {'id':album['id'],'apple_music_id':album['id'],'catalog_album_name':attrs.get('name'),'apple_music_url':attrs.get('url'),'apple_music_artist_id':artists[0]['id'] if artists else None,'album_art_url':artwork,'release_date':attrs.get('releaseDate'),'copyright':attrs.get('copyright'),'record_label':attrs.get('recordLabel'),'track_count':attrs.get('trackCount'),'genres':attrs.get('genreNames',[]),'total_runtime':sum(t['duration'] or 0 for t in tracks),'tracks':tracks}

    def recent_artist_albums(self,album_id,limit=6):
        album=self.request('catalog/us/albums/'+str(album_id),params={'include':'artists'}).get('data',[])
        if not album:return []
        artists=album[0].get('relationships',{}).get('artists',{}).get('data',[])
        if not artists:return []
        artist_id=artists[0]['id']
        result=self.request('catalog/us/artists/'+str(artist_id)+'/view/full-albums',params={'limit':100})
        releases=[]
        for item in result.get('data',[]):
            attrs=item.get('attributes',{})
            url=attrs.get('url') or ''
            if str(item.get('id')) == str(album_id) or not url.startswith('https://music.apple.com/'):
                continue
            artwork=(attrs.get('artwork') or {}).get('url','').replace('{w}','300').replace('{h}','300')
            releases.append({'id':item['id'],'name':attrs.get('name',''),'artist_name':attrs.get('artistName',''),
                             'release_date':attrs.get('releaseDate'),'artwork_url':artwork or None,'url':url})
        releases.sort(key=lambda item:item['release_date'] or '',reverse=True)
        return releases[:limit]


class AppleMusicError(RuntimeError):
    def __init__(self,status):
        self.status=status
        super().__init__(f'Apple Music returned status {status}')
