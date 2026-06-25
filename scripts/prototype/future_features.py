# Future Feature Structure (Not implemented in Dec-18 prototype)

track_representation = {
    "track_id": None,
    "artist": None,
    "title": None,
    "genre": None,
    "tags": [],             # raw + expanded
    "duration": None,
    "audio_url": None,

    # planned future features
    "metadata_vector": None,
    "audio_timbre_vector": None,
    "rhythm_vector": None,
    "energy_vector": None,
    "embedding_vector": None
}

# planned user-controlled weights
similarity_weights = {
    "w_genre": None,
    "w_timbre": None,
    "w_rhythm": None,
    "w_energy": None,
    "w_mood": None
}
