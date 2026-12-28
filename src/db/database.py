"""Catalog queries over S3 Parquet; serialized in-memory staging for mutations."""
import functools
import threading
import time
from datetime import date, datetime, timezone
from src.db.schema import SCHEMAS, create_tables, validate
from src.db.storage import S3Catalog, connect


def rows(conn, sql, params=()):
    result = conn.execute(sql, params)
    names = [column[0] for column in result.description]
    return [dict(zip(names, row)) for row in result.fetchall()]


def synchronized(fn):
    @functools.wraps(fn)
    def call(self, *args, **kwargs):
        with self.lock:
            self.refresh()
            return fn(self, *args, **kwargs)
    return call


class Database:
    def __init__(self, storage=None, records=None):
        self.lock = threading.RLock()
        self.conn = connect()
        self.storage = storage if records is None else None
        self.manifest = None
        self.etag = None
        self.refreshed_at = 0
        if records is not None:
            create_tables(self.conn)
            for table, items in records.items():
                for item in items:
                    insert(self.conn, table, item, preserve_id=True)
        else:
            self.storage = storage or S3Catalog()
            self.refresh(force=True)

    def refresh(self, force=False):
        if not self.storage or (not force and time.monotonic()-self.refreshed_at < 30):
            return
        manifest, etag = self.storage.read_pointer()
        if not manifest:
            raise RuntimeError('Import the S3 catalog before starting the API')
        if etag != self.etag or force:
            self.storage.load_views(self.conn, manifest)
            self.manifest, self.etag = manifest, etag
        # Temporary instance-role credentials are renewed, never persisted.
        self.storage.configure(self.conn)
        self.refreshed_at = time.monotonic()

    def close(self):
        self.conn.close()

    @staticmethod
    def filters(genre=None, year=None, review_source=None, has_apple_music=None, min_rating=None, search=None):
        clauses, params = [], []
        if search and search.strip():
            clauses.append('(contains(lower(a.band_name), lower(?)) OR contains(lower(a.album_name), lower(?)))')
            params += [search.strip(), search.strip()]
        if genre:
            clauses.append('(contains(lower(a.genre),lower(?)) OR EXISTS (SELECT 1 FROM album_genres ag JOIN genres g ON g.id=ag.genre_id WHERE ag.album_id=a.id AND contains(lower(g.name),lower(?))))')
            params += [genre,genre]
        if year:
            clauses.append('year(a.release_date)=?');params.append(year)
        if review_source:
            clauses.append('EXISTS (SELECT 1 FROM reviews r WHERE r.album_id=a.id AND r.source=?)');params.append(review_source)
        if has_apple_music:
            clauses.append("a.apple_music_id IS NOT NULL AND a.apple_music_id<>''")
        if min_rating is not None:
            clauses.append('(SELECT avg(rating) FROM reviews r WHERE r.album_id=a.id)>=?');params.append(min_rating)
        return (' AND '.join(clauses) or 'true'), params

    @synchronized
    def count_albums(self, **filters):
        where, params = self.filters(**filters)
        return self.conn.execute(f'SELECT count(*) FROM albums a WHERE {where}',params).fetchone()[0]

    @synchronized
    def get_albums(self, limit=20, offset=0, **filters):
        where, params = self.filters(**filters)
        albums=rows(self.conn, f'SELECT a.* FROM albums a LEFT JOIN (SELECT album_id,max(review_date) AS latest FROM reviews GROUP BY album_id) r ON r.album_id=a.id WHERE {where} ORDER BY latest DESC NULLS LAST, release_date DESC NULLS LAST, a.id DESC LIMIT ? OFFSET ?',params+[limit,offset])
        return self.details(albums)

    def details(self, albums):
        if not albums:return []
        ids=[a['id'] for a in albums]
        marks=','.join('?' for _ in ids)
        children={}
        for name, sql in [('songs',f'SELECT * FROM songs WHERE album_id IN ({marks}) ORDER BY disc_number,track_number,id'),('reviews',f'SELECT * FROM reviews WHERE album_id IN ({marks}) ORDER BY review_date DESC NULLS LAST,id'),('genres',f'SELECT ag.album_id,g.id,g.name FROM album_genres ag JOIN genres g ON g.id=ag.genre_id WHERE ag.album_id IN ({marks}) ORDER BY g.name')]:
            children[name]={}
            for row in rows(self.conn,sql,ids):
                children[name].setdefault(row['album_id'],[]).append(row)
        for album in albums:
            if album.get('local_art_path'):
                from urllib.parse import quote
                album['album_art_url']='/api/covers/'+quote(album['local_art_path'].split('/')[-1])
            for name in children:album[name]=children[name].get(album['id'],[])
            ratings=[r['rating'] for r in album['reviews'] if r['rating'] is not None]
            album['avg_rating']=sum(ratings)/len(ratings) if ratings else None
            album['song_count']=len(album['songs'])
            album['review_sources']=list(dict.fromkeys(r['source'] for r in album['reviews']))
            album['total_runtime_formatted']=duration(album['total_runtime'])
            for song in album['songs']:song['duration_formatted']=duration(song['duration'])
        return albums

    @synchronized
    def get_album_details(self, album_id):
        albums=self.details(rows(self.conn,'SELECT * FROM albums WHERE id=?',[album_id]))
        return albums[0] if albums else None

    @synchronized
    def get_all_genres(self):
        return rows(self.conn,'SELECT id,name FROM genres ORDER BY name')

    @synchronized
    def get_review_sources(self):
        return [r[0] for r in self.conn.execute('SELECT DISTINCT source FROM reviews ORDER BY source').fetchall()]

    @synchronized
    def score_safety(self):
        review=rows(self.conn,'SELECT r.id AS review_id,r.album_id,a.band_name,a.album_name,r.rating,r.source,r.review_date AS date FROM reviews r JOIN albums a ON a.id=r.album_id WHERE r.rating>=4 AND r.review_date IS NOT NULL ORDER BY r.review_date DESC,r.id DESC LIMIT 1')
        from zoneinfo import ZoneInfo
        return {'days':(datetime.now(ZoneInfo('America/Los_Angeles')).date()-review[0]['date']).days if review else None,'last_high_rating':review[0] if review else None}

    @synchronized
    def mutate(self, callback, reason):
        if not self.storage:
            self.conn.execute('BEGIN')
            try:
                result=callback(self.conn);validate(self.conn);self.conn.execute('COMMIT');return result
            except Exception:
                self.conn.execute('ROLLBACK');raise
        staging=connect()
        try:
            self.storage.load_views(staging,self.manifest,prefix='original_')
            create_tables(staging)
            for table in SCHEMAS:staging.execute(f'INSERT INTO {table} SELECT * FROM original_{table}')
            result=callback(staging)
            manifest=self.storage.publish(staging,self.etag,reason,previous=self.manifest)
            if manifest['generation'] != self.manifest['generation']:
                self.refresh(force=True)
            return result
        finally:
            staging.close()

    def ingest(self, items):
        def apply(conn):
            for item in items: upsert_item(conn,item)
            return {'processed':len(items)}
        return self.mutate(apply,'Scraped review batch')

    def delete_album(self, album_id):
        def apply(conn):
            if not conn.execute('SELECT 1 FROM albums WHERE id=?',[album_id]).fetchone():return False
            for table in ('songs','reviews','album_genres'):conn.execute(f'DELETE FROM {table} WHERE album_id=?',[album_id])
            conn.execute('DELETE FROM albums WHERE id=?',[album_id]);return True
        return self.mutate(apply,'Administrator deleted album')

    def add_album(self, data):
        return self.mutate(lambda c:insert(c,'albums',data),'Administrator added album')

    def add_review(self, data):
        return self.mutate(lambda c:insert(c,'reviews',data),'Administrator added review')

    def add_song(self, data):
        return self.mutate(lambda c:insert(c,'songs',data),'Administrator added song')


def duration(milliseconds):
    if not milliseconds:return None
    seconds=milliseconds//1000
    return f'{seconds//3600}:{seconds//60%60:02d}:{seconds%60:02d}' if seconds>=3600 else f'{seconds//60}:{seconds%60:02d}'


def insert(conn,table,data,preserve_id=False):
    data={k:v for k,v in data.items() if k in SCHEMAS[table]}
    if 'id' in SCHEMAS[table] and not (preserve_id and data.get('id') is not None):
        data['id']=conn.execute(f'SELECT coalesce(max(id),0)+1 FROM {table}').fetchone()[0]
    for key in ('created_at','updated_at'):
        if key in SCHEMAS[table]:data.setdefault(key,datetime.now(timezone.utc).replace(tzinfo=None))
    names=list(data)
    conn.execute(f'INSERT INTO {table} ({",".join(names)}) VALUES ({",".join("?" for _ in names)})',[data[n] for n in names])
    return data


def update(conn,table,identity,data):
    data={k:v for k,v in data.items() if k in SCHEMAS[table] and k not in ('id','created_at','updated_at') and v is not None}
    old=rows(conn,f'SELECT * FROM {table} WHERE id=?',[identity])[0]
    # Ignore timestamp-only differences so an identical rerun writes no objects.
    data={k:v for k,v in data.items() if str(old[k]) != str(v)}
    if not data:return
    data['updated_at']=datetime.now(timezone.utc).replace(tzinfo=None)
    conn.execute(f'UPDATE {table} SET '+','.join(k+'=?' for k in data)+' WHERE id=?',list(data.values())+[identity])


def upsert_item(conn,item):
    album=item['album'];review=item.get('review') or {}
    # Review URL is stable even when Apple metadata changes the display name.
    found=None
    if review.get('review_url'):
        found=conn.execute('SELECT album_id FROM reviews WHERE source=? AND review_url=?',[review.get('source','AngryMetalGuy'),review['review_url']]).fetchone()
    if not found:
        found=conn.execute('SELECT id FROM albums WHERE lower(band_name)=lower(?) AND lower(album_name)=lower(?)',[album['band_name'],album['album_name']]).fetchone()
    if found:
        album_id=found[0];update(conn,'albums',album_id,album)
    else:
        album_id=insert(conn,'albums',album)['id']
    if review:
        review={**review,'album_id':album_id}
        old=conn.execute('SELECT id FROM reviews WHERE album_id=? AND source=? AND (review_url=? OR external_review_id=?)',[album_id,review['source'],review.get('review_url'),review.get('external_review_id')]).fetchone()
        if old:update(conn,'reviews',old[0],review)
        else:insert(conn,'reviews',review)
    for song in item.get('songs',[]):
        song={**song,'album_id':album_id,'disc_number':song.get('disc_number') or 1}
        old=conn.execute('SELECT id FROM songs WHERE album_id=? AND coalesce(disc_number,1)=? AND track_number=?',[album_id,song['disc_number'],song.get('track_number')]).fetchone()
        if old:update(conn,'songs',old[0],song)
        else:insert(conn,'songs',song)
    for name in album.get('genres',[]):
        if isinstance(name,dict):name=name['name']
        row=conn.execute('SELECT id FROM genres WHERE name=?',[name]).fetchone()
        genre_id=row[0] if row else insert(conn,'genres',{'name':name})['id']
        if not conn.execute('SELECT 1 FROM album_genres WHERE album_id=? AND genre_id=?',[album_id,genre_id]).fetchone():
            conn.execute('INSERT INTO album_genres VALUES (?,?)',[album_id,genre_id])
