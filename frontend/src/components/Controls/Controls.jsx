import React from "react";
import "./Controls.css";

/**
 * Controls Component
 * ------------------
 * This component renders the recommendation-control screen.
 *
 * Current layout target:
 * - Broad page heading: Recommendation Controls
 * - Centre column: Genre Presets (2 x 4 circular grid)
 * - Right column: Surprise toggle + Genre Navigation + Similarity Preferences
 *
 * Note:
 * This component does not trigger playback. Playback belongs to NowPlaying.
 */

export default function Controls({
  preset,
  setPreset,
  genre,
  setGenre,
  hybridWeights,
  onWeightChange,
  surprise,
  setSurprise,
}) {
  const presets = [
    { label: "Ambient", key: "ambient" },
    { label: "House", key: "house" },
    { label: "Folk", key: "folk" },
    { label: "Jazz", key: "jazz" },
    { label: "Rock", key: "rock" },
    { label: "Electronic", key: "electronic" },
    { label: "Techno", key: "techno" },
    { label: "Drum & Bass", key: "drum and bass" },
  ];

  function renderSlider(label, value, onChange) {
    return (
      <div className="controls-slider-block">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <label className="controls-sub-label">{label}</label>
          <span style={{ fontSize: "12px", fontWeight: "600", color: "#fdfdfd", opacity: 0.7, fontFamily: "Inter, sans-serif" }}>
            {value}
          </span>
        </div>
        <input
          type="range"
          min="0"
          max="100"
          step="1"
          value={value}
          className="similarity-slider"
          onChange={(e) => onChange(Number(e.target.value))}
        />
      </div>
    );
  }

  
  return (
    <section className="controls-page">
      <h1 className="controls-page-title">Recommendation Controls</h1>

      <div className="controls-layout">
        {/* ---------------------------------- */}
        {/* MIDDLE COLUMN: GENRE PRESETS       */}
        {/* ---------------------------------- */}
        <div className="controls-presets-column">
          <h2 className="controls-section-title">Genre Presets</h2>

          <div className="controls-presets-grid">
            {presets.map((p) => {
              const active = preset === p.key;

              return (
                <button
                  key={p.key}
                  type="button"
                  className={`preset-btn ${active ? "active" : ""}`}
                  onClick={() => setPreset(preset === p.key ? null : p.key)}
                >
                  <div className="preset-outer">
                    {active && <div className="preset-inner" />}
                  </div>

                  <span className="preset-label">{p.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* ---------------------------------- */}
        {/* RIGHT COLUMN: CONTROL STACK        */}
        {/* ---------------------------------- */}
        <div className="controls-right-column">
          <div className="controls-group">
            <h2 className="controls-section-title">Surprise Toggle</h2>

            <button
              type="button"
              className={`preset-btn surprise-toggle ${surprise ? "active" : ""}`}
              onClick={() => setSurprise(!surprise)}
            >
              <div className="preset-outer">
                {surprise && <div className="preset-inner" />}
              </div>

              <span className="preset-label">{surprise ? "On" : "Off"}</span>
            </button>
          </div>

          <div className="controls-group">
            <h2 className="controls-section-title">Genre Navigation</h2>
            {renderSlider("Stay in Genre", genre, setGenre)}
          </div>

          <div className="controls-group">
            <h2 className="controls-section-title">Similarity Preferences</h2>

            {renderSlider(
              "Energy",
              hybridWeights.energy,
              (value) => onWeightChange("energy", value)
            )}

            {renderSlider(
              "Tags",
              hybridWeights.tags,
              (value) => onWeightChange("tags", value)
            )}

            {renderSlider(
              "Rhythm",
              hybridWeights.rhythm,
              (value) => onWeightChange("rhythm", value)
            )}

            {renderSlider(
              "Timbre",
              hybridWeights.timbre,
              (value) => onWeightChange("timbre", value)
            )}
          </div>
        </div>
      </div>
    </section>
  );
}