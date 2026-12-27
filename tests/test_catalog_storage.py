import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from botocore.exceptions import ClientError
from src.db.database import Database, rows, insert
from src.db.schema import create_tables,validate
from src.db.storage import S3Catalog,connect

class LocalS3:
    def __init__(self,folder):self.folder=Path(folder);self.puts=[];self.fail=False
    def put_object(self,*,Bucket,Key,Body,**kwargs):
        path=self.folder/Key
        if self.fail:raise RuntimeError('Simulated upload failure')
        if kwargs.get('IfNoneMatch')=='*' and path.exists():raise RuntimeError('Duplicate object')
        if 'IfMatch' in kwargs and (not path.exists() or self.etag(path.read_bytes()) != kwargs['IfMatch']):raise RuntimeError('Conflicting publication')
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(Body);self.puts.append(Key)
        return {'ETag':self.etag(Body)}
    def get_object(self,*,Bucket,Key):
        path=self.folder/Key
        if not path.exists():raise ClientError({'Error':{'Code':'NoSuchKey'}},'GetObject')
        data=path.read_bytes();return {'Body':io.BytesIO(data),'ETag':self.etag(data)}
    @staticmethod
    def etag(data):return '"'+hashlib.sha256(data).hexdigest()+'"'

class TestStorage(S3Catalog):
    def __init__(self,folder):
        self.bucket='test-bucket';self.key='catalog/current.json';self.etag=None;self.manifest=None;self.s3=LocalS3(folder)
    def configure(self,conn):pass
    def load_views(self,conn,manifest,prefix=''):
        parent=self
        class Proxy:
            def execute(self,sql,*args):
                return conn.execute(sql.replace('s3://test-bucket',str(parent.s3.folder)),*args)
        return super().load_views(Proxy(),manifest,prefix)

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.storage=TestStorage(self.folder.name)
        c=connect();create_tables(c)
        insert(c,'albums',{'band_name':'Band','album_name':'Album'})
        self.storage.publish(c,None,'test');c.close()
        self.db=Database(storage=self.storage)
    def tearDown(self):self.db.close();self.folder.cleanup()
    def item(self,title='Track'):
        return {'album':{'band_name':'Band','album_name':'Album','genres':['Metal']},'review':{'source':'AngryMetalGuy','review_url':'https://www.angrymetalguy.com/test/','rating':4.5,'review_date':'2026-12-01'},'songs':[{'title':title,'track_number':1,'disc_number':1}]}
    def test_append_update_rerun_and_delete(self):
        base=self.db.manifest['tables']['albums']['files'][0]['key']
        self.db.ingest([self.item()]);self.db.refresh(force=True)
        count=len(self.storage.s3.puts)
        self.db.ingest([self.item()])
        self.assertEqual(len(self.storage.s3.puts),count,'Identical reruns must upload no data')
        self.db.ingest([self.item('Corrected')])
        self.assertEqual(self.db.get_album_details(1)['songs'][0]['title'],'Corrected')
        self.assertEqual(self.db.manifest['tables']['albums']['files'][0]['key'],base)
        self.db.delete_album(1)
        self.assertEqual(self.db.count_albums(),0)
        self.assertEqual(validate(self.db.conn)['songs'],0)
    def test_new_album_appends_only_one_data_chunk(self):
        self.db.add_album({'band_name':'Other','album_name':'New'})
        m=self.db.manifest
        parquet=[x for x in m['changes'] if x['key'].endswith('.parquet')]
        self.assertEqual(len(parquet),1)
        delta=connect()
        self.assertEqual(delta.execute('SELECT count(*) FROM read_parquet(?)',[str(Path(self.folder.name)/parquet[0]['key'])]).fetchone()[0],1)
        delta.close()
        self.assertEqual(self.db.count_albums(),2)
    def test_upload_failure_keeps_published_catalog(self):
        original=self.storage.s3.get_object(Bucket='',Key=self.storage.key)['Body'].read()
        self.storage.s3.fail=True
        with self.assertRaises(RuntimeError):self.db.add_album({'band_name':'Other','album_name':'New'})
        self.assertEqual(self.db.count_albums(),1)
        self.assertEqual(self.storage.s3.get_object(Bucket='',Key=self.storage.key)['Body'].read(),original)
    def test_orphan_is_rejected(self):
        with self.assertRaises(ValueError):self.db.add_song({'album_id':999,'title':'Orphan'})
        self.assertEqual(validate(self.db.conn)['songs'],0)
    def test_stale_writer_cannot_replace_manifest(self):
        other=Database(storage=self.storage)
        try:
            self.db.add_album({'band_name':'First','album_name':'Write'})
            with self.assertRaises(RuntimeError):other.add_album({'band_name':'Second','album_name':'Stale'})
            self.assertEqual(self.db.count_albums(),2)
        finally:other.close()

if __name__=='__main__':unittest.main()
