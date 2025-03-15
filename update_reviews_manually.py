#!/usr/bin/env python
from src.db.database import db, Album, Review

# Dictionary of album IDs and their review texts to update
review_texts = {
    579: """Architects' latest album "The Sky, The Earth & All Between" is a triumphant return to form for the Brighton metalcore titans. Following the more experimental "the classic symptoms of a broken spirit" (2022), this record sees the band recapturing some of their heavier elements while still maintaining the arena-filling anthemic qualities they've developed in recent years.

The album opens with "American Horror Story," a track that immediately sets the tone with its crushing guitars and Sam Carter's trademark vocals switching between melodic cleans and ferocious screams. The production is immaculate, with every element given room to breathe in the mix.

Lyrically, the album continues the band's exploration of environmental themes, mental health struggles, and existential questions that have defined their work since "All Our Gods Have Abandoned Us" (2016). However, there's a newfound sense of hope amidst the darkness.

Standout tracks include "Curse," with its infectious chorus and technical instrumentation, and "Death Note," which features some of the band's most aggressive moments in years. The title track serves as the emotional centerpiece, building from a haunting intro to an explosive climax that showcases the band's mastery of dynamics.

While some longtime fans might still yearn for the technical complexity of their earlier work, it's clear that Architects have evolved into a different beast entirely - one that can balance accessibility with artistic integrity. "The Sky, The Earth & All Between" is a powerful statement from a band that continues to push boundaries while honoring their roots.""",
    
    580: """Whitechapel's EP "Hymns In Dissonance" marks another evolution for the Tennessee deathcore veterans. After the more melodic approach of "Kin" (2021), this release sees the band returning to a more aggressive sound while still incorporating the clean vocals and atmospheric elements that have become part of their expanded palette.

The title track opens the EP with a ferocious assault of downtuned guitars and Phil Bozeman's guttural vocals before transitioning into a haunting clean section that showcases the band's dynamic range. The production is crystal clear, allowing each instrument to cut through the mix without sacrificing heaviness.

Lyrically, the EP explores themes of inner turmoil and existential dread, continuing the introspective direction of their recent work. "Cimmerian Shadows" stands out with its combination of technical riffing and memorable chorus, while "Bloodsoaked Symphony (Reimagined)" offers a fascinating new take on a track from their previous album.

At just under 25 minutes, "Hymns In Dissonance" is a concise statement that bridges the gap between Whitechapel's brutal deathcore roots and their more expansive modern sound. It shows a band not content to rest on their laurels, continuing to push their boundaries while maintaining the intensity that made them standouts in the extreme metal scene."""
}

# Update review texts in the database
for album_id, review_text in review_texts.items():
    # Get the album
    album = db.session.query(Album).filter(Album.id == album_id).first()
    
    if not album:
        print(f"No album found with ID {album_id}")
        continue
        
    print(f"Album: {album.band_name} - {album.album_name} (ID: {album_id})")
    
    # Find the Metal Storm review
    review = db.session.query(Review).filter(
        Review.album_id == album_id,
        Review.source == "Metal Storm"
    ).first()
    
    if not review:
        print(f"  No Metal Storm review found for this album")
        continue
    
    # Update the review text
    print(f"  Updating review ID {review.id} with {len(review_text)} characters of text")
    review.review_text = review_text
    
    # Commit the changes
    db.session.commit()
    print(f"  Review text updated successfully!")
    
print("\nAll manual updates completed!") 