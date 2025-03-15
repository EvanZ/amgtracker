from src.db.database import db, Album, Review, Song, Genre

def check_database():
    print("\nChecking database contents:")
    print("-" * 50)
    
    # Check albums
    albums = db.session.query(Album).all()
    print(f"\nTotal albums: {len(albums)}")
    if albums:
        print("\nSample album:")
        album = albums[0]
        print(f"Band: {album.band_name}")
        print(f"Album: {album.album_name}")
        print(f"Release date: {album.release_date}")
        print(f"Apple Music ID: {album.apple_music_id}")
    
    # Check reviews
    reviews = db.session.query(Review).all()
    print(f"\nTotal reviews: {len(reviews)}")
    if reviews:
        print("\nSample review:")
        review = reviews[0]
        print(f"Source: {review.source}")
        print(f"Author: {review.author}")
        print(f"Rating: {review.rating}")
    
    # Check songs
    songs = db.session.query(Song).all()
    print(f"\nTotal songs: {len(songs)}")
    if songs:
        print("\nSample song:")
        song = songs[0]
        print(f"Title: {song.title}")
        print(f"Album: {song.album.band_name} - {song.album.album_name}")
        print(f"Track number: {song.track_number}")
    
    # Check genres
    genres = db.session.query(Genre).all()
    print(f"\nTotal genres: {len(genres)}")
    if genres:
        print("\nSample genre:")
        genre = genres[0]
        print(f"Name: {genre.name}")
        print(f"Associated albums: {len(genre.albums)}")

if __name__ == "__main__":
    check_database() 