// src/api/tracks.js

const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000/api";

/**
 * Request the first track for a new listening session.
 *
 * Parameters:
 *   preset      -> optional preset genre
 *   genre       -> structural genre slider (stay vs drift)
 *   weights     -> hybrid feature weights (timbre/rhythm/energy/tags)
 *   surprise    -> exploratory mode toggle
 */
export async function playFirst(preset, genre, weights = {}, surprise = false) {

  const params = new URLSearchParams();

  if (preset) params.append("genre", preset);
  if (genre !== undefined) params.append("genre_control", genre);

  // Hybrid weight sliders
  if (weights.timbre !== undefined) params.append("timbre", weights.timbre);
  if (weights.rhythm !== undefined) params.append("rhythm", weights.rhythm);
  if (weights.energy !== undefined) params.append("energy", weights.energy);
  if (weights.tags !== undefined) params.append("tags", weights.tags);

  // Surprise toggle
  params.append("surprise", surprise);

  const res = await fetch(`${BASE_URL}/play_first?${params.toString()}`);

  if (!res.ok) {
    throw new Error("Failed to fetch first track");
  }

  return await res.json();
}


/**
 * Request the next recommendation based on the currently playing track.
 *
 * Parameters:
 *   currentId   -> currently playing track
 *   preset      -> optional preset genre
 *   genre       -> structural genre slider
 *   weights     -> hybrid feature weights
 *   surprise    -> exploratory mode
 *   recentIds   -> playback history for recency filtering
 */
export async function nextTrack(
  currentId,
  preset,
  genre,
  weights = {},
  surprise = false,
  recentIds = []
) {

  const params = new URLSearchParams();

  params.append("current_id", currentId);

  if (preset) params.append("genre", preset);
  if (genre !== undefined) params.append("genre_control", genre);

  // Hybrid sliders
  if (weights.timbre !== undefined) params.append("timbre", weights.timbre);
  if (weights.rhythm !== undefined) params.append("rhythm", weights.rhythm);
  if (weights.energy !== undefined) params.append("energy", weights.energy);
  if (weights.tags !== undefined) params.append("tags", weights.tags);

  // Surprise toggle
  params.append("surprise", surprise);

  // Recency-aware ranking
  if (recentIds.length > 0) {
    params.append("recent_ids", recentIds.join(","));
  }

  const res = await fetch(`${BASE_URL}/next_track?${params.toString()}`);

  if (!res.ok) {
    throw new Error("Failed to fetch next track");
  }

  return await res.json();
}