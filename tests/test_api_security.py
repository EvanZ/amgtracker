import unittest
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
    def test_internal_ingestion(self):
        response=self.client.post('/internal/ingest',headers={'Authorization':'Bearer test-internal-token'},json={'items':[]})
        self.assertEqual(response.status_code,200)

if __name__=='__main__':unittest.main()
