import unittest
import time
from unittest.mock import patch, PropertyMock
from fastapi.testclient import TestClient
from src.db.database import Database
from backend.api import main

class APISecurityTests(unittest.TestCase):
    def setUp(self):
        self.db=Database(records={'albums':[{'id':1,'band_name':'Band','album_name':'Album'}]})
        self.patches=[patch.object(main,'db',self.db),patch.object(main,'ADMIN_PASSWORD','test-password'),patch.object(main,'SESSION_SECRET','test-session-secret'),patch.object(main,'INTERNAL_TOKEN','test-internal-token')]
        for p in self.patches:p.start()
        self.client=TestClient(main.app,base_url=main.ORIGIN)
    def tearDown(self):
        self.client.close();self.db.close()
        for p in reversed(self.patches):p.stop()
    def test_public_read_and_denied_write(self):
        self.assertEqual(self.client.get('/albums').status_code,200)
        self.assertEqual(self.client.delete('/albums/1').status_code,401)
        self.assertEqual(self.client.post('/internal/ingest',json={'items':[]}).status_code,401)
    def test_youtube_lookup_uses_catalog_album_and_hides_backend_errors(self):
        with patch('backend.utils.youtube.get_youtube_embed_url',return_value='https://www.youtube-nocookie.com/embed/abcdefghijk') as lookup:
            response=self.client.get('/albums/1/youtube')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['embed_url'],'https://www.youtube-nocookie.com/embed/abcdefghijk')
        lookup.assert_called_once_with('Band','Album')
        self.assertEqual(self.client.get('/albums/999/youtube').status_code,404)
        with patch('backend.utils.youtube.get_youtube_embed_url',side_effect=RuntimeError('private key detail')):
            unavailable=self.client.get('/albums/1/youtube')
        self.assertEqual(unavailable.status_code,503)
        self.assertNotIn('private key detail',unavailable.text)
    def test_origin_and_admin_cookie(self):
        self.assertEqual(self.client.post('/auth/login',json={'password':'test-password'}).status_code,403)
        response=self.client.post('/auth/login',headers={'Origin':main.ORIGIN},json={'password':'test-password'})
        self.assertEqual(response.status_code,200)
        self.assertIn('HttpOnly',response.headers['set-cookie'])
        self.assertIn('Secure',response.headers['set-cookie'])
        # The production cookie is scoped to /api; the proxy strips that prefix.
        self.client.cookies.set('amg_admin',response.cookies['amg_admin'],path='/')
        self.assertEqual(self.client.delete('/albums/1',headers={'Origin':'https://example.com'}).status_code,403)
        self.assertEqual(self.client.delete('/albums/1',headers={'Origin':main.ORIGIN}).status_code,200)
    def sign_in(self):
        response=self.client.post('/auth/login',headers={'Origin':main.ORIGIN},json={'password':'test-password'})
        self.client.cookies.set('amg_admin',response.cookies['amg_admin'],path='/')
        return response
    def test_admin_session_is_remembered_and_renewed(self):
        response=self.sign_in()
        self.assertIn('Max-Age=2592000',response.headers['set-cookie'])
        old_expiry=int(response.cookies['amg_admin'].split('.')[0])
        with patch('backend.api.main.time.time',return_value=time.time()+86400):
            renewed=self.client.get('/auth/status')
        self.assertTrue(renewed.json()['authenticated'])
        self.assertGreater(int(renewed.cookies['amg_admin'].split('.')[0]),old_expiry)
    def test_admin_and_apple_errors_are_distinct(self):
        response=self.client.post('/scrape',headers={'Origin':main.ORIGIN},json={})
        self.assertEqual(response.headers['x-amg-auth-reason'],'admin-session')
        missing=self.client.get('/apple-music/session')
        self.assertEqual(missing.headers['x-amg-auth-reason'],'apple-user')
        with patch.object(main.client,'request',side_effect=main.AppleMusicError(401)):
            response=self.client.get('/apple-music/session',headers={'Music-User-Token':'test-user-token'})
        self.assertEqual(response.headers['x-amg-auth-reason'],'apple-user')
        with patch.object(main.client,'request',side_effect=main.AppleMusicError(403)):
            denied=self.client.get('/apple-music/session',headers={'Music-User-Token':'test-user-token'})
        self.assertEqual(denied.status_code,403)
        self.assertEqual(denied.headers['x-amg-auth-reason'],'apple-permission')
    def test_apple_session_check_is_read_only(self):
        with patch.object(main.client,'request',return_value={'data':[]}) as request:
            response=self.client.get('/apple-music/session',headers={'Music-User-Token':'test-user-token'})
        self.assertEqual(response.json(),{'authorized':True})
        request.assert_called_once_with('me/storefront',user_token='test-user-token',method='GET',payload=None)
        self.assertEqual(response.headers['cache-control'],'no-store')
    def test_existing_admin_cookie_migrates_and_logout_clears_both(self):
        response=self.sign_in()
        cookie=response.cookies['amg_admin']
        self.client.cookies.clear()
        self.client.cookies.set('amg_owner',cookie,path='/')
        status=self.client.get('/auth/status')
        self.assertTrue(status.json()['authenticated'])
        self.assertIn('amg_admin',status.cookies)
        logout=self.client.post('/auth/logout',headers={'Origin':main.ORIGIN})
        headers=logout.headers.get_list('set-cookie')
        self.assertTrue(any('amg_admin=' in h and 'Max-Age=0' in h for h in headers))
        self.assertTrue(any('amg_owner=' in h and 'Max-Age=0' in h for h in headers))
    def test_developer_token_is_available_without_admin_access(self):
        with patch.object(main.client,'is_configured',return_value=True),patch.object(type(main.client),'developer_token',new_callable=PropertyMock,return_value='public-developer-token'):
            response=self.client.get('/apple-music/developer-token')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(response.json(),{'developerToken':'public-developer-token'})
    def test_visitors_use_separate_apple_accounts_without_admin(self):
        def personal(path,*,user_token,**kwargs):
            return {'data':[{'id':'playlist-for-'+user_token}]}
        second=TestClient(main.app,base_url=main.ORIGIN)
        try:
            with patch.object(main.client,'request',side_effect=personal) as request:
                a=self.client.get('/apple-music/playlists',headers={'Music-User-Token':'visitor-a'})
                b=second.get('/apple-music/playlists',headers={'Music-User-Token':'visitor-b'})
                again=self.client.get('/apple-music/playlists',headers={'Music-User-Token':'visitor-a'})
            self.assertEqual(a.status_code,200)
            self.assertEqual(b.status_code,200)
            self.assertEqual(a.json(),again.json())
            self.assertNotEqual(a.json(),b.json())
            self.assertEqual([call.kwargs['user_token'] for call in request.call_args_list],['visitor-a','visitor-b','visitor-a'])
            self.assertEqual(a.headers['cache-control'],'no-store')
            self.assertFalse(self.client.get('/auth/status').json()['authenticated'])
        finally:second.close()
    def test_playlist_list_follows_apple_pages(self):
        def response(path,**kwargs):
            if path == 'me/library/playlists':return {'data':[{'id':'first'}],'next':'/v1/me/library/playlists?offset=1'}
            if path == 'me/library/playlists?offset=1':return {'data':[{'id':'second'}]}
            raise AssertionError(path)
        with patch.object(main.client,'request',side_effect=response) as request:
            result=self.client.get('/apple-music/playlists',headers={'Music-User-Token':'visitor-a'})
        self.assertEqual([item['id'] for item in result.json()['data']],['first','second'])
        self.assertEqual([call.kwargs['user_token'] for call in request.call_args_list],['visitor-a','visitor-a'])
    def test_apple_writes_require_visitor_token_and_origin_but_not_admin(self):
        headers={'Origin':main.ORIGIN,'Music-User-Token':'visitor-a'}
        def response(path,**kwargs):
            if path.startswith('catalog/us/albums/'):return {'data':[{'relationships':{}}]}
            return {'data':[]}
        with patch.object(main.client,'request',side_effect=response) as request,patch.object(main.client,'get_album_details',return_value={'tracks':[{'apple_music_id':'123'}]}):
            added=self.client.post('/apple-music/library/add',headers=headers,json={'album_id':'123'})
            self.assertEqual(added.status_code,200)
            playlist=self.client.post('/apple-music/playlists/add',headers=headers,json={'album_id':'123','playlist_id':'p.test'})
            self.assertEqual(playlist.status_code,200)
            self.assertTrue(all(c.kwargs['user_token']=='visitor-a' for c in request.call_args_list))
            request.reset_mock()
            denied=self.client.post('/apple-music/library/add',headers={'Origin':'https://example.com','Music-User-Token':'visitor-a'},json={'album_id':'123'})
            self.assertEqual(denied.status_code,403)
            missing=self.client.post('/apple-music/library/add',headers={'Origin':main.ORIGIN},json={'album_id':'123'})
            self.assertEqual(missing.status_code,401)
            request.assert_not_called()
        self.assertEqual(self.client.delete('/albums/1',headers=headers).status_code,401)
        with patch('backend.review_queue.enqueue_update') as enqueue:
            self.assertEqual(self.client.post('/scrape',headers=headers,json={}).status_code,401)
            enqueue.assert_not_called()
    def test_library_saved_status(self):
        headers={'Origin':main.ORIGIN,'Music-User-Token':'visitor-a'}
        tracks={'tracks':[{'apple_music_id':'1'},{'apple_music_id':'2'},{'apple_music_id':'3'}]}
        def response(path,**kwargs):
            if path.startswith('catalog/us/albums/'):return {'data':[{'relationships':{'library':{'data':[{'id':'library-album'}]}}}]}
            return {}
        with patch.object(main.client,'request',side_effect=response) as request,patch.object(main.client,'get_album_details',return_value=tracks):
            saved=self.client.get('/apple-music/albums/42/saved',headers=headers)
            self.assertEqual(saved.json(),{'saved':True})
            self.assertEqual(request.call_args.args[0],'catalog/us/albums/42')
            self.assertEqual(request.call_args.kwargs['params'],{'include':'library'})
            library=self.client.post('/apple-music/library/add',headers=headers,json={'album_id':'42'})
            self.assertEqual(library.json()['message'],'Already saved in your library.')
        self.assertEqual(saved.headers['cache-control'],'no-store')
    def test_playlist_add_sends_album_tracks_without_playlist_lookup(self):
        headers={'Origin':main.ORIGIN,'Music-User-Token':'visitor-a'}
        album={'tracks':[{'apple_music_id':'11'},{'apple_music_id':'12'}]}
        with patch.object(main.client,'get_album_details',return_value=album),patch.object(main.client,'request',return_value={}) as request:
            result=self.client.post('/apple-music/playlists/add',headers=headers,json={'album_id':'42','playlist_id':'p.test'})
        self.assertEqual(result.status_code,200)
        request.assert_called_once_with('me/library/playlists/p.test/tracks',user_token='visitor-a',method='POST',payload={'data':[{'id':'11','type':'songs'},{'id':'12','type':'songs'}]})
    def test_recent_artist_albums_use_public_catalog(self):
        with patch.object(main.db,'get_album_details',return_value={'apple_music_id':'42'}),patch.object(main.client,'recent_artist_albums',return_value=[{'id':'43','name':'Next'}]) as lookup:
            response=self.client.get('/albums/1/more-by-artist')
        self.assertEqual(response.json()['items'],[{'id':'43','name':'Next'}])
        lookup.assert_called_once_with('42')
    def test_manual_update_sends_message_without_scheduler_access(self):
        self.sign_in()
        with patch('backend.review_queue.enqueue_update',return_value='request-123') as enqueue:
            response=self.client.post('/scrape',headers={'Origin':main.ORIGIN},json={})
        self.assertEqual(response.status_code,202)
        self.assertEqual(response.json()['request_id'],'request-123')
        enqueue.assert_called_once_with()
    def test_manual_update_handles_queue_unavailability(self):
        self.sign_in()
        with patch('backend.review_queue.enqueue_update',side_effect=RuntimeError('private diagnostic')):
            response=self.client.post('/scrape',headers={'Origin':main.ORIGIN},json={})
        self.assertEqual(response.status_code,503)
        self.assertNotIn('private diagnostic',response.text)
        self.assertEqual(self.client.get('/albums').status_code,200)
    def test_internal_ingestion(self):
        response=self.client.post('/internal/ingest',headers={'Authorization':'Bearer test-internal-token'},json={'items':[]})
        self.assertEqual(response.status_code,200)

if __name__=='__main__':unittest.main()
