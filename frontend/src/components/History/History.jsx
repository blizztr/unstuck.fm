import React from "react";
import "./History.css";

/**
 * History Component
 * -----------------
 * Displays the user's current track and prior recommendation trail.
 *
 * Design rules:
 * - The current track can be shown separately at the top.
 * - Previous tracks come from navigationHistory.
 * - Clicking a history item restores that track and its explanation.
 * - Replaying from history must NOT create a new history entry.
 */

export default function History({
  currentTrack,
  navigationHistory,
  onSelectHistoryTrack,
}) {
  const previousTracks = [...navigationHistory].reverse();

  return (
    <section className="history-page">
      <h1 className="history-page-title">History</h1>

      <div className="history-content">
        <section className="history-current-section">
          <h2 className="history-section-title">Current Track</h2>

          {currentTrack ? (
            <button
              type="button"
              className="history-card history-card-current"
              onClick={() => onSelectHistoryTrack(currentTrack, null)}
            >
              <div className="history-card-art">
                {currentTrack.image_url ? (
                  <img
                    src={currentTrack.image_url}
                    alt={`${currentTrack.title} cover`}
                    className="history-card-image"
                  />
                ) : (
                  <div className="history-card-image history-card-image-fallback" />
                )}
              </div>

              <div className="history-card-text">
                <h3 className="history-card-title">{currentTrack.title}</h3>
                <p className="history-card-artist">{currentTrack.artist}</p>
              </div>
            </button>
          ) : (
            <p className="history-empty-text">No track is currently loaded.</p>
          )}
        </section>

        <section className="history-list-section">
          <h2 className="history-section-title">Previously Visited</h2>

          {previousTracks.length > 0 ? (
            <div className="history-list">
              {previousTracks.map((entry, index) => {
                const track = entry.track;
                const explanation = entry.explanation || null;

                return (
                  <button
                    key={`${track.track_id}-${index}`}
                    type="button"
                    className="history-card"
                    onClick={() => onSelectHistoryTrack(track, explanation)}
                  >
                    <div className="history-card-art">
                      {track.image_url ? (
                        <img
                          src={track.image_url}
                          alt={`${track.title} cover`}
                          className="history-card-image"
                        />
                      ) : (
                        <div className="history-card-image history-card-image-fallback" />
                      )}
                    </div>

                    <div className="history-card-text">
                      <h3 className="history-card-title">{track.title}</h3>
                      <p className="history-card-artist">{track.artist}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          ) : (
            <p className="history-empty-text">
              No recommendation history yet.
            </p>
          )}
        </section>
      </div>
    </section>
  );
}