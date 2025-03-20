import scrapy
from datetime import date


class AlbumItem(scrapy.Item):
    """Item for an album."""
    band_name = scrapy.Field()
    album_name = scrapy.Field()
    genre = scrapy.Field()
    release_date = scrapy.Field()
    album_art_url = scrapy.Field()
    amg_artwork_url = scrapy.Field()
    apple_music_id = scrapy.Field()
    apple_music_artist_id = scrapy.Field()
    apple_music_url = scrapy.Field()
    copyright = scrapy.Field()
    record_label = scrapy.Field()
    track_count = scrapy.Field()
    total_runtime = scrapy.Field()
    embed_code = scrapy.Field()
    genres = scrapy.Field()  # List of genre strings


class ReviewItem(scrapy.Item):
    """Item for a review."""
    band_name = scrapy.Field()  # For linking with Album
    album_name = scrapy.Field()  # For linking with Album
    source = scrapy.Field()
    author = scrapy.Field()
    rating = scrapy.Field()
    review_text = scrapy.Field()
    review_url = scrapy.Field()
    review_date = scrapy.Field()
    external_review_id = scrapy.Field()
    publication_date = scrapy.Field()


class SongItem(scrapy.Item):
    """Item for a song."""
    album_band_name = scrapy.Field()  # For linking with Album
    album_name = scrapy.Field()       # For linking with Album
    track_number = scrapy.Field()
    disc_number = scrapy.Field()
    title = scrapy.Field()
    duration = scrapy.Field()
    apple_music_id = scrapy.Field()
    preview_url = scrapy.Field()


class MetalAlbumItem(scrapy.Item):
    """Container item for a metal album with its review and songs."""
    album = scrapy.Field()       # AlbumItem
    review = scrapy.Field()      # ReviewItem
    songs = scrapy.Field()       # List of SongItem 