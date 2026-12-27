import unittest
import time
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.db.database import Database
from backend.api import main

class APISecurityTests(unittest.TestCase):
    def setUp(self):
        self.db=Database(records={'albums':[{'id':1,'band_name':'Band','album_name':'Album'}]})
        self.patches=[patch.object(main,'db',self.db),patch.object(main,'OWNER_PASSWORD','test-password'),patch.object(main,'SESSION_SECRET','test-session-secret'),patch.object(main,'INTERNAL_TOKEN','test-internal-token')]
        for p in self.patches:p.start()
        self.client=TestClient(main.app,base_url=main.ORIGIN)
    def tearDown(self):
        self.client.close();self.db.close()
        for p in reversed(self.patches):p.stop()
    def test_public_read_and_denied_write(self):
        self.assertEqual(self.client.get('/albums').status_code,200)
        self.assertEqual(self.client.delete('/albums/1').status_code,401)
        self.assertEqual(self.client.post('/internal/ingest',json={'items':[]}).status_code,401)
    def test_origin_and_owner_cookie(self):
        self.assertEqual(self.client.post('/auth/login',json={'password':'test-password'}).status_code,403)
        response=self.client.post('/auth/login',headers={'Origin':main.ORIGIN},json={'password':'test-password'})
        self.assertEqual(response.status_code,200)
        self.assertIn('HttpOnly',response.headers['set-cookie'])
        self.assertIn('Secure',response.headers['set-cookie'])
        # The production cookie is scoped to /api; the proxy strips that prefix.
        self.client.cookies.set('amg_owner',response.cookies['amg_owner'],path='/')
        self.assertEqual(self.client.delete('/albums/1',headers={'Origin':'https://example.com'}).status_code,403)
        self.assertEqual(self.client.delete('/albums/1',headers={'Origin':main.ORIGIN}).status_code,200)
    def sign_in(self):
        response=self.client.post('/auth/login',headers={'Origin':main.ORIGIN},json={'password':'test-password'})
        self.client.cookies.set('amg_owner',response.cookies['amg_owner'],path='/')
        return response
    def test_owner_session_is_remembered_and_renewed(self):
        response=self.sign_in()
        self.assertIn('Max-Age=2592000',response.headers['set-cookie'])
        old_expiry=int(response.cookies['amg_owner'].split('.')[0])
        with patch('backend.api.main.time.time',return_value=time.time()+86400):
            renewed=self.client.get('/auth/status')
        self.assertTrue(renewed.json()['authenticated'])
        self.assertGreater(int(renewed.cookies['amg_owner'].split('.')[0]),old_expiry)
    def test_owner_and_apple_errors_are_distinct(self):
        response=self.client.get('/apple-music/session')
        self.assertEqual(response.headers['x-amg-auth-reason'],'owner-session')
        self.sign_in()
        with patch.object(main.client,'request',side_effect=main.AppleMusicError(401)):
            response=self.client.get('/apple-music/session',headers={'Music-User-Token':'test-user-token'})
        self.assertEqual(response.headers['x-amg-auth-reason'],'apple-user')
        with patch.object(main.client,'request',side_effect=main.AppleMusicError(403)):
            denied=self.client.get('/apple-music/session',headers={'Music-User-Token':'test-user-token'})
        self.assertEqual(denied.status_code,403)
        self.assertEqual(denied.headers['x-amg-auth-reason'],'apple-permission')
    def test_apple_session_check_is_read_only(self):
        self.sign_in()
        with patch.object(main.client,'request',return_value={'data':[]}) as request:
            response=self.client.get('/apple-music/session',headers={'Music-User-Token':'test-user-token'})
        self.assertEqual(response.json(),{'authorized':True})
        request.assert_called_once_with('me/storefront',user_token='test-user-token',method='GET',payload=None)
        self.assertEqual(response.headers['cache-control'],'no-store')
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
