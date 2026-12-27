"""Append-only S3 Parquet datasets + conditional publication of current.json.

DuckDB connections are in memory. Readers query S3 objects directly. A writer
materializes a small staging catalog in memory, validates it, uploads only changed
rows as Parquet and portable JSON, then atomically changes a manifest pointer.
Failed publication never replaces the reader's complete generation.
"""
import hashlib
import json
import os
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
import boto3
import duckdb
from botocore.config import Config
from botocore.exceptions import ClientError
from src.db.schema import SCHEMA_VERSION, SCHEMAS, create_tables, validate


def literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def primary_key(table):
    return ['album_id','genre_id'] if table == 'album_genres' else (['version_num'] if table == 'alembic_version' else ['id'])

def connect():
    config = {'threads': '2', 'memory_limit': '512MB', 'max_temp_directory_size': '0B'}
    if os.getenv('DUCKDB_EXTENSION_DIRECTORY'):
        config['extension_directory'] = os.environ['DUCKDB_EXTENSION_DIRECTORY']
    return duckdb.connect(':memory:', config=config)


class S3Catalog:
    def __init__(self):
        self.bucket = os.environ['AMG_BUCKET']
        self.region = os.getenv('AWS_REGION', 'us-west-1')
        self.session = boto3.Session(region_name=self.region)
        self.s3 = self.session.client('s3', config=Config(retries={'max_attempts':4, 'mode':'standard'}, connect_timeout=10, read_timeout=60))
        self.key = 'catalog/current.json'
        self.etag = None
        self.manifest = None

    def configure(self, conn):
        conn.execute('LOAD httpfs')
        credentials = self.session.get_credentials().get_frozen_credentials()
        # Never log this SQL or expose DuckDB exceptions containing secret SQL.
        statement = f"CREATE OR REPLACE SECRET amg_s3 (TYPE S3, KEY_ID {literal(credentials.access_key)}, SECRET {literal(credentials.secret_key)}, SESSION_TOKEN {literal(credentials.token or '')}, REGION {literal(self.region)}, SCOPE {literal('s3://' + self.bucket)})"
        try:
            conn.execute(statement)
        except Exception:
            raise RuntimeError('Could not configure S3 credentials') from None

    def read_pointer(self):
        try:
            obj = self.s3.get_object(Bucket=self.bucket, Key=self.key)
        except ClientError as exc:
            if exc.response['Error']['Code'] == 'NoSuchKey':
                return None, None
            raise
        manifest = json.loads(obj['Body'].read())
        if manifest['schema_version'] != SCHEMA_VERSION:
            raise RuntimeError('Unsupported catalog schema version')
        return manifest, obj['ETag']

    def load_views(self, conn, manifest, prefix=''):
        self.configure(conn)
        conn.execute('BEGIN')
        try:
            for table, columns in SCHEMAS.items():
                entries = manifest['tables'][table]['files']
                if not entries or any(not item['key'].startswith(f'catalog/tables/{table}/') or not item['key'].endswith('.parquet') for item in entries):
                    raise ValueError('Invalid catalog object path')
                paths = '[' + ','.join(literal('s3://'+self.bucket+'/'+item['key']) for item in entries) + ']'
                keys = primary_key(table)
                conn.execute(f"CREATE OR REPLACE VIEW {prefix}{table} AS SELECT {','.join(columns)} FROM (SELECT *, row_number() OVER (PARTITION BY {','.join(keys)} ORDER BY _revision DESC) AS _rank FROM read_parquet({paths})) WHERE _rank=1 AND NOT _deleted")
            conn.execute('COMMIT')
        except Exception:
            conn.execute('ROLLBACK')
            raise

    def publish(self, staging, expected_etag, reason, previous=None):
        counts = validate(staging)
        generation = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:12]
        revision = previous['revision'] + 1 if previous else 1
        import copy
        manifest = {'schema_version':SCHEMA_VERSION, 'revision':revision, 'generation':generation, 'created_at':datetime.now(timezone.utc).isoformat(), 'reason':reason, 'row_counts':counts, 'tables':copy.deepcopy(previous['tables']) if previous else {}, 'changes':[]}
        if previous:
            self.load_views(staging, previous, prefix='original_')
        with tempfile.TemporaryDirectory(prefix='amg-publish-') as folder:
            for table, columns in SCHEMAS.items():
                staging.execute('DROP TABLE IF EXISTS delta')
                if previous:
                    equality = ' AND '.join(f'n.{k} IS NOT DISTINCT FROM o.{k}' for k in primary_key(table))
                    staging.execute(f"CREATE TEMP TABLE delta AS SELECT *, {revision}::BIGINT AS _revision, false AS _deleted FROM (SELECT * FROM {table} EXCEPT SELECT * FROM original_{table}) UNION ALL SELECT *, {revision}::BIGINT AS _revision, true AS _deleted FROM original_{table} o WHERE NOT EXISTS (SELECT 1 FROM {table} n WHERE {equality})")
                    if staging.execute('SELECT count(*) FROM delta').fetchone()[0] == 0:
                        continue
                else:
                    staging.execute(f'CREATE TEMP TABLE delta AS SELECT *, {revision}::BIGINT AS _revision, false AS _deleted FROM {table}')
                    manifest['tables'][table] = {'files':[]}
                for fmt in ('parquet', 'json'):
                    path = Path(folder) / f'{table}.{fmt}'
                    options = 'FORMAT PARQUET, COMPRESSION ZSTD' if fmt == 'parquet' else 'FORMAT JSON, ARRAY true'
                    staging.execute(f'COPY delta TO {literal(path)} ({options})')
                    body = path.read_bytes()
                    checksum = hashlib.sha256(body).hexdigest()
                    key = f'catalog/tables/{table}/{generation}.{fmt}'
                    self.s3.put_object(Bucket=self.bucket, Key=key, Body=body, ServerSideEncryption='AES256', Metadata={'sha256':checksum}, IfNoneMatch='*')
                    remote = self.s3.get_object(Bucket=self.bucket, Key=key)
                    if hashlib.sha256(remote['Body'].read()).hexdigest() != checksum:
                        raise RuntimeError('S3 checksum verification failed')
                    entry = {'key':key, 'sha256':checksum, 'bytes':len(body)}
                    manifest['changes'].append(entry)
                    if fmt == 'parquet':
                        manifest['tables'][table]['files'].append(entry)
            if previous and not manifest['changes']:
                return previous
            check = connect()
            try:
                self.load_views(check, manifest)
                if validate(check) != counts:
                    raise RuntimeError('Remote row counts changed during publication')
            finally:
                check.close()
            raw = json.dumps(manifest).encode()
            self.s3.put_object(Bucket=self.bucket, Key='catalog/manifests/'+generation+'.json', Body=raw, ContentType='application/json', ServerSideEncryption='AES256', IfNoneMatch='*')
            condition = {'IfMatch':expected_etag} if expected_etag else {'IfNoneMatch':'*'}
            result = self.s3.put_object(Bucket=self.bucket, Key=self.key, Body=raw, ContentType='application/json', ServerSideEncryption='AES256', **condition)
            self.manifest, self.etag = manifest, result['ETag']
        return manifest

    def record_status(self, success, message, run_id=None):
        record = {'success':success, 'message':message, 'run_id':run_id, 'at':datetime.now(timezone.utc).isoformat()}
        body = json.dumps(record).encode()
        key = 'operations/events/' + datetime.now(timezone.utc).strftime('%Y-%m-%dT%H%M%SZ') + '-' + uuid.uuid4().hex + '.json'
        for destination in (key, 'operations/latest.json'):
            self.s3.put_object(Bucket=self.bucket, Key=destination, Body=body, ContentType='application/json', ServerSideEncryption='AES256')
        return record

    def latest_status(self):
        try:
            return json.loads(self.s3.get_object(Bucket=self.bucket, Key='operations/latest.json')['Body'].read())
        except ClientError as exc:
            if exc.response['Error']['Code'] == 'NoSuchKey':
                return {'success':True, 'message':'Catalog imported; first scheduled update pending.'}
            raise

    def prune(self, days=30):
        # Retain all shared data fragments. Only old manifest histories expire;
        # never delete files referenced by any current dataset or source snapshot.
        current, _ = self.read_pointer()
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        pending = []
        for page in self.s3.get_paginator('list_objects_v2').paginate(Bucket=self.bucket, Prefix='catalog/manifests/'):
            for obj in page.get('Contents', []):
                if not obj['Key'].endswith('/'+current['generation']+'.json') and obj['LastModified'] < cutoff:
                    pending.append({'Key':obj['Key']})
                    if len(pending) == 1000:
                        self.s3.delete_objects(Bucket=self.bucket, Delete={'Objects':pending}); pending=[]
        if pending:
            self.s3.delete_objects(Bucket=self.bucket, Delete={'Objects':pending})


def import_snapshot(folder):
    folder = Path(folder)
    source = json.loads((folder/'manifest.json').read_text())
    storage = S3Catalog()
    existing, _ = storage.read_pointer()
    if existing:
        raise RuntimeError('Catalog already exists; refusing to overwrite it')
    conn = connect()
    create_tables(conn)
    try:
        for table, columns in SCHEMAS.items():
            path = folder/'json'/f'{table}.json'
            entry = next(f for f in source['files'] if f['path'] == f'json/{table}.json')
            body = path.read_bytes()
            if len(body) != entry['bytes'] or hashlib.sha256(body).hexdigest() != entry['sha256']:
                raise ValueError(f'{table}: source checksum mismatch')
            rows = json.loads(body)
            if any(set(row) != set(columns) for row in rows):
                raise ValueError(f'{table}: source columns differ from versioned schema')
            if rows:
                conn.executemany(f'INSERT INTO {table} VALUES (' + ','.join('?' for _ in columns) + ')', [[row[name] for name in columns] for row in rows])
            # Typed round trip checks every value, not merely row counts.
            actual = conn.execute(f'SELECT * FROM {table}').fetchall()
            from datetime import date
            def normalized(value):
                if isinstance(value, (date, datetime)):
                    return value.isoformat()
                return value
            for original, restored in zip(rows, actual):
                for (name, kind), value in zip(columns.items(), restored):
                    expected = original[name]
                    if expected is not None and kind == 'TIMESTAMP':
                        expected = datetime.fromisoformat(expected).replace(tzinfo=None).isoformat()
                    if normalized(value) != expected:
                        raise ValueError(f'{table}.{name}: typed round-trip mismatch')
        if validate(conn) != source['table_rows']:
            raise ValueError('Snapshot row counts do not match')
        result = storage.publish(conn, None, 'Verified PostgreSQL JSON migration')
        storage.record_status(True, 'Catalog migration verified; daily updates are ready.')
        return result
    finally:
        conn.close()

if __name__ == '__main__':
    import sys
    print(json.dumps(import_snapshot(sys.argv[1]), indent=2))
