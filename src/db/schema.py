"""Version 1 portable catalog schema, including every source export column."""
SCHEMA_VERSION = 1
SCHEMAS = {
    'albums': {'id':'BIGINT', 'band_name':'VARCHAR', 'album_name':'VARCHAR', 'release_date':'DATE', 'genre':'VARCHAR', 'album_art_url':'VARCHAR', 'apple_music_url':'VARCHAR', 'created_at':'TIMESTAMP', 'updated_at':'TIMESTAMP', 'apple_music_id':'VARCHAR', 'apple_music_artist_id':'VARCHAR', 'total_runtime':'BIGINT', 'copyright':'VARCHAR', 'record_label':'VARCHAR', 'track_count':'BIGINT', 'local_art_path':'VARCHAR', 'embed_code':'VARCHAR', 'bandcamp_url':'VARCHAR'},
    'genres': {'id':'BIGINT', 'name':'VARCHAR', 'created_at':'TIMESTAMP', 'updated_at':'TIMESTAMP'},
    'reviews': {'id':'BIGINT', 'album_id':'BIGINT', 'source':'VARCHAR', 'author':'VARCHAR', 'rating':'DOUBLE', 'review_text':'VARCHAR', 'review_url':'VARCHAR', 'review_date':'DATE', 'created_at':'TIMESTAMP', 'updated_at':'TIMESTAMP', 'external_review_id':'VARCHAR'},
    'songs': {'id':'BIGINT', 'album_id':'BIGINT', 'track_number':'BIGINT', 'title':'VARCHAR', 'duration':'BIGINT', 'created_at':'TIMESTAMP', 'updated_at':'TIMESTAMP', 'apple_music_id':'VARCHAR', 'disc_number':'BIGINT', 'preview_url':'VARCHAR'},
    'album_genres': {'album_id':'BIGINT', 'genre_id':'BIGINT'},
    'alembic_version': {'version_num':'VARCHAR'},
}

def create_tables(conn):
    for table, columns in SCHEMAS.items():
        conn.execute(f'CREATE TABLE {table} (' + ', '.join(f'{name} {kind}' for name,kind in columns.items()) + ')')

def validate(conn):
    counts = {}
    for table, columns in SCHEMAS.items():
        counts[table] = conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
        if 'id' in columns:
            n, distinct, nonnull = conn.execute(f'SELECT count(*), count(DISTINCT id), count(id) FROM {table}').fetchone()
            if n != distinct or n != nonnull:
                raise ValueError(f'{table}: duplicate or missing ID')
    for child, column, parent in [('reviews','album_id','albums'),('songs','album_id','albums'),('album_genres','album_id','albums'),('album_genres','genre_id','genres')]:
        if conn.execute(f'SELECT count(*) FROM {child} c LEFT JOIN {parent} p ON c.{column}=p.id WHERE c.{column} IS NOT NULL AND p.id IS NULL').fetchone()[0]:
            raise ValueError(f'{child}: orphan {column}')
    for table, keys in [('albums','band_name, album_name'),('genres','name'),('album_genres','album_id, genre_id')]:
        if conn.execute(f'SELECT count(*) FROM (SELECT {keys} FROM {table} GROUP BY {keys} HAVING count(*)>1)').fetchone()[0]:
            raise ValueError(f'{table}: duplicate natural key')
    for table, field in [('albums','band_name'),('albums','album_name'),('genres','name'),('reviews','source'),('songs','title')]:
        if conn.execute(f'SELECT count(*) FROM {table} WHERE {field} IS NULL').fetchone()[0]:
            raise ValueError(f'{table}: missing {field}')
    return counts
