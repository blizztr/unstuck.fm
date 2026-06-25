import React, { useEffect, useState, useRef, useCallback } from "react";
import "./NowPlaying.css";

// ── Base URL — same pattern as tracks.js ─────────────────────────────────────
const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000/api";

// ── Waveform constants — finalised settings ───────────────────────────────────
const WF_W          = 560;
const WF_H          = 120;
const WF_CX         = WF_H / 2;
const WF_LAYERS     = 14;
const WF_FALLOFF    = 0.75;
const WF_OPACITY    = 0.04;
const WF_STROKE     = 0.5;
const WF_HEIGHT     = 0.37;
const WF_TENSION    = 0.35;

function NowPlaying({
  track,
  explanation,
  onPlay,
  onNext,
  onPrevious,
  hasPrevious,
  hasTrack,
}) {
  // ── Refs ──────────────────────────────────────────────────────────────────
  const audioRef               = useRef(null);
  const svgRef                 = useRef(null);
  const peaksRef               = useRef(null);
  const isDragging             = useRef(false);
  const consecutiveAudioFailures = useRef(0);
  const autoSkipTimeout        = useRef(null);
  const latestOnNext           = useRef(onNext);
  const audioUnlocked          = useRef(false);
  const isAdvancing            = useRef(false);

  // ── State ─────────────────────────────────────────────────────────────────
  const [audioError, setAudioError]           = useState("");
  const [isPlaying, setIsPlaying]             = useState(false);
  const [isExplanationOpen, setIsExplanationOpen] = useState(true);

  useEffect(() => {
    latestOnNext.current = onNext;
  }, [onNext]);

  // ── Catmull-Rom spline ────────────────────────────────────────────────────
  function catmullRom(points, tension) {
    if (points.length < 2) return "";
    let d = `M ${points[0].x} ${points[0].y}`;
    for (let i = 0; i < points.length - 1; i++) {
      const p0 = points[Math.max(0, i - 1)];
      const p1 = points[i];
      const p2 = points[i + 1];
      const p3 = points[Math.min(points.length - 1, i + 2)];
      const cp1x = p1.x + (p2.x - p0.x) * tension / 2;
      const cp1y = p1.y + (p2.y - p0.y) * tension / 2;
      const cp2x = p2.x - (p3.x - p1.x) * tension / 2;
      const cp2y = p2.y - (p3.y - p1.y) * tension / 2;
      d += ` C ${cp1x} ${cp1y}, ${cp2x} ${cp2y}, ${p2.x} ${p2.y}`;
    }
    return d;
  }

  // ── Waveform renderer ─────────────────────────────────────────────────────
  const renderWaveform = useCallback((progress = 0) => {
    const svg = svgRef.current;
    if (!svg) return;
    svg.innerHTML = "";

    const peaks = peaksRef.current;
    if (!peaks) return;

    const ch = peaks.samples || peaks.peaks;
    if (!ch || !ch[0]) return;

    const ch1 = ch[0];
    const ch2 = ch[1] || ch[0];
    const n = ch1.length;
    const progressX = progress * WF_W;
    const signal = ch1.map((v, i) => (v + (ch2[i] || v)) / 2);

    // Clip paths
    const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");

    const clipPlayed = document.createElementNS("http://www.w3.org/2000/svg", "clipPath");
    clipPlayed.setAttribute("id", "wf-clip-played");
    const rectPlayed = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rectPlayed.setAttribute("x", 0); rectPlayed.setAttribute("y", 0);
    rectPlayed.setAttribute("width", progressX); rectPlayed.setAttribute("height", WF_H);
    clipPlayed.appendChild(rectPlayed);

    const clipUnplayed = document.createElementNS("http://www.w3.org/2000/svg", "clipPath");
    clipUnplayed.setAttribute("id", "wf-clip-unplayed");
    const rectUnplayed = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rectUnplayed.setAttribute("x", progressX); rectUnplayed.setAttribute("y", 0);
    rectUnplayed.setAttribute("width", WF_W - progressX); rectUnplayed.setAttribute("height", WF_H);
    clipUnplayed.appendChild(rectUnplayed);

    defs.appendChild(clipPlayed);
    defs.appendChild(clipUnplayed);
    svg.appendChild(defs);

    // Draw layers
    for (let layer = 0; layer < WF_LAYERS; layer++) {
      const scale   = Math.pow(WF_FALLOFF, layer);
      const opacity = Math.max(0.02, 1 - layer * WF_OPACITY);
      const sw      = Math.max(0.15, WF_STROKE - layer * 0.03);

      const pts = signal.map((v, i) => ({
        x: (i / (n - 1)) * WF_W,
        y: WF_CX - v * WF_CX * WF_HEIGHT * scale,
      }));

      const d = catmullRom(pts, WF_TENSION);

      // Unplayed — dimmed
      const pathUnplayed = document.createElementNS("http://www.w3.org/2000/svg", "path");
      pathUnplayed.setAttribute("d", d);
      pathUnplayed.setAttribute("fill", "none");
      pathUnplayed.setAttribute("stroke", `rgba(255,255,255,${(opacity * 0.30).toFixed(3)})`);
      pathUnplayed.setAttribute("stroke-width", sw);
      pathUnplayed.setAttribute("clip-path", "url(#wf-clip-unplayed)");
      svg.appendChild(pathUnplayed);

      // Played — bright
      const pathPlayed = document.createElementNS("http://www.w3.org/2000/svg", "path");
      pathPlayed.setAttribute("d", d);
      pathPlayed.setAttribute("fill", "none");
      pathPlayed.setAttribute("stroke", `rgba(255,255,255,${opacity.toFixed(3)})`);
      pathPlayed.setAttribute("stroke-width", sw);
      pathPlayed.setAttribute("clip-path", "url(#wf-clip-played)");
      svg.appendChild(pathPlayed);
    }
  }, []);

  // ── Fetch peaks when track changes ────────────────────────────────────────
  useEffect(() => {
    isAdvancing.current = false;

    if (!track || !track.audio_url) {
      return;
    }

    setIsPlaying(false);
    setAudioError("");
    peaksRef.current = null;

    if (autoSkipTimeout.current) {
      clearTimeout(autoSkipTimeout.current);
      autoSkipTimeout.current = null;
    }

    // Set audio source
    const audio = audioRef.current;
    if (audio) {
      audio.src = track.audio_url;
      audio.load();
    }

    // Fetch peaks
    fetch(`${BASE_URL}/peaks/${track.track_id}`)
      .then(res => {
        if (!res.ok) throw new Error(`peaks fetch failed: ${res.status}`);
        return res.json();
      })
      .then(data => {
        peaksRef.current = data;
        renderWaveform(0);
      })
      .catch(err => {
        // Graceful fallback — waveform just stays empty, audio still plays
      });

  }, [track, renderWaveform]);

  // ── Audio event listeners ─────────────────────────────────────────────────
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleCanPlay = () => {
      consecutiveAudioFailures.current = 0;
      setAudioError("");
      audio.play()
        .then(() => {
          setIsPlaying(true);
        })
        .catch(() => {});
    };

    const handleTimeUpdate = () => {
      if (!audio.duration) return;
      const progress = audio.currentTime / audio.duration;
      renderWaveform(progress);
    };

    const handleEnded = () => {
      if (isAdvancing.current) {
        return;
      }
      isAdvancing.current = true;
      setIsPlaying(false);
      consecutiveAudioFailures.current = 0;
      if (latestOnNext.current) latestOnNext.current();
    };

    const handleError = (e) => {
      const err = audio.error;
      setIsPlaying(false);
      consecutiveAudioFailures.current += 1;

      if (consecutiveAudioFailures.current >= 4) {
        setAudioError("Several tracks could not be loaded. Please press Next to continue.");
        return;
      }

      setAudioError("Track could not be loaded. Skipping...");
      autoSkipTimeout.current = setTimeout(() => {
        if (latestOnNext.current) latestOnNext.current();
      }, 400);
    };

    audio.addEventListener("canplay", handleCanPlay);
    audio.addEventListener("timeupdate", handleTimeUpdate);
    audio.addEventListener("ended", handleEnded);
    audio.addEventListener("error", handleError);

    return () => {
      audio.removeEventListener("canplay", handleCanPlay);
      audio.removeEventListener("timeupdate", handleTimeUpdate);
      audio.removeEventListener("ended", handleEnded);
      audio.removeEventListener("error", handleError);
    };
  }, [renderWaveform]);

  // ── Scrubbing event listeners ─────────────────────────────────────────────
  useEffect(() => {
    const svg = svgRef.current;
    const audio = audioRef.current;
    if (!svg || !audio) return;

    const seekToPosition = (clientX) => {
      if (!audio.duration) return;
      const rect = svg.getBoundingClientRect();
      const progress = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
      audio.currentTime = progress * audio.duration;
      renderWaveform(progress);
    };

    const onMouseDown = (e) => { isDragging.current = true; seekToPosition(e.clientX); };
    const onTouchStart = (e) => { isDragging.current = true; seekToPosition(e.touches[0].clientX); };
    const onMouseMove = (e) => { if (isDragging.current) seekToPosition(e.clientX); };
    const onTouchMove = (e) => {
      if (isDragging.current) {
        seekToPosition(e.touches[0].clientX);
        e.preventDefault();
      }
    };
    const onMouseUp = () => { isDragging.current = false; };
    const onTouchEnd = () => { isDragging.current = false; };

    svg.addEventListener("mousedown", onMouseDown);
    svg.addEventListener("touchstart", onTouchStart, { passive: true });
    window.addEventListener("mousemove", onMouseMove);
    window.addEventListener("touchmove", onTouchMove, { passive: false });
    window.addEventListener("mouseup", onMouseUp);
    window.addEventListener("touchend", onTouchEnd);

    return () => {
      svg.removeEventListener("mousedown", onMouseDown);
      svg.removeEventListener("touchstart", onTouchStart);
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("touchmove", onTouchMove);
      window.removeEventListener("mouseup", onMouseUp);
      window.removeEventListener("touchend", onTouchEnd);
    };
  }, [renderWaveform]);

  // ── Cleanup on unmount ────────────────────────────────────────────────────
  useEffect(() => {
    return () => {
      if (autoSkipTimeout.current) clearTimeout(autoSkipTimeout.current);
      const audio = audioRef.current;
      if (audio) { audio.pause(); audio.src = ""; }
    };
  }, []);

  // ── AudioContext unlock ───────────────────────────────────────────────────
  function unlockAudioContext() {
    if (audioUnlocked.current) {
      return;
    }
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const buffer = ctx.createBuffer(1, 1, 22050);
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.connect(ctx.destination);
      source.start(0);
      audioUnlocked.current = true;
    } catch (e) {
    }
  }

  // ── Play / pause toggle ───────────────────────────────────────────────────
  const handleTogglePlay = () => {
    unlockAudioContext();

    const audio = audioRef.current;

    if (track && audio) {
      if (isPlaying) {
        audio.pause();
        setIsPlaying(false);
      } else {
        audio.play()
          .then(() => { setIsPlaying(true); })
          .catch(() => {});
      }
      return;
    }

    if (onPlay) onPlay();
  };

  // ── Formatting helpers ────────────────────────────────────────────────────
  const formatReason = (reason) => {
    if (reason === "first_track_selection") return "Initial track selection";
    if (reason === "two_stage_hybrid_baseline") return "Hybrid match with genre guidance";
    if (reason === "single_track_fallback") return "Single-track fallback";
    return reason || "-";
  };

  const formatYesNo = (value) => {
    if (value === true) return "Yes";
    if (value === false) return "No";
    return "-";
  };

  const formatMode = (value) => {
    if (value === true) return "On";
    if (value === false) return "Off";
    return "-";
  };

  const formatNumber = (value, digits = 3) =>
    typeof value === "number" ? value.toFixed(digits) : "-";

  const formatFeatureName = (key) => {
    if (key === "metadata") return "Tags";
    if (key === "timbre") return "Timbre";
    if (key === "rhythm") return "Rhythm";
    if (key === "energy") return "Energy";
    return key;
  };

  const formatLicenseLabel = (value) => {
    if (!value || value === "-") return "-";
    return value.replace(/^cc-/i, "CC-").toUpperCase();
  };

  const formatSourceLabel = (value) => {
    if (!value || value === "-") return "-";
    const normalised = String(value).trim().toLowerCase();
    if (normalised === "jamendo") return "Jamendo";
    if (normalised === "internet_archive") return "Internet Archive";
    return value;
  };

  const renderRow = (label, value, key) => (
    <div className="exp-row" key={key}>
      <span className="exp-label">{label}</span>
      <span className="exp-value">{value}</span>
    </div>
  );

  const renderNumberRows = (obj) => {
    if (!obj || typeof obj !== "object") return null;
    return Object.entries(obj).map(([key, value]) =>
      renderRow(formatFeatureName(key), formatNumber(value), key)
    );
  };

  const renderSliderRows = (obj) => {
    if (!obj || typeof obj !== "object") return null;
    return Object.entries(obj).map(([key, value]) =>
      renderRow(formatFeatureName(key), value, key)
    );
  };

  const renderSection = (title, content) => {
    if (!content) return null;
    const items = (Array.isArray(content) ? content : [content])
      .filter(Boolean)
      .map((item, index) => {
        if (React.isValidElement(item)) {
          return React.cloneElement(item, { key: item.key ?? `${title}-${index}` });
        }
        return item;
      });
    if (items.length === 0) return null;
    return (
      <div className="exp-section">
        <div className="exp-section-title">{title}</div>
        <div className="exp-section-body">{items}</div>
      </div>
    );
  };

  const isFirstTrack = explanation?.reason === "first_track_selection";

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="player-layout">

      {/* Hidden audio element */}
      <audio ref={audioRef} style={{ display: "none" }} />

      {/* Main player column */}
      <div className="player-main">
        <div className="now-container">
          <div className="album-box">
            {track ? (
              <img className="album-art" src={track.image_url} alt="album" />
            ) : (
              <div className="album-placeholder">album cover</div>
            )}

            <div className="track-meta">
              <div className="track-meta-row">
                <div className="track-artist">{track?.artist || "artist"}</div>

                {track && (
                  <div className="track-info-hover">
                    <button
                      type="button"
                      className="track-info-btn"
                      aria-label="Track information"
                      tabIndex={-1}
                    >
                      i
                    </button>
                    <div className="track-info-popover">
                      {track?.license_type && (
                        <div className="track-info-line">
                          <span className="track-info-label">License</span>
                          <span className="track-info-value">{formatLicenseLabel(track.license_type)}</span>
                        </div>
                      )}
                      {track?.release_year && (
                        <div className="track-info-line">
                          <span className="track-info-label">Year</span>
                          <span className="track-info-value">{track.release_year}</span>
                        </div>
                      )}
                      {track?.source && (
                        <div className="track-info-line">
                          <span className="track-info-label">Source</span>
                          <span className="track-info-value">{formatSourceLabel(track.source)}</span>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
              <div className="track-title">{track?.title || "song title"}</div>
            </div>
          </div>

          {/* Transport controls */}
          <div className="player-controls">
            <button
              className={`nav-btn ${hasPrevious ? "" : "disabled"}`}
              disabled={!hasPrevious}
              onClick={onPrevious}
            >
              ❮
            </button>
            <button className="play-btn" onClick={handleTogglePlay}>
              {isPlaying
                ? <span className="icon-pause"><span /><span /></span>
                : <span className="icon-play" />
              }
            </button>
            <button
              className={`nav-btn ${hasTrack ? "" : "disabled"}`}
              disabled={!hasTrack}
              onClick={onNext}
            >
              ❯
            </button>
          </div>

          {/* Custom SVG waveform */}
          <div className="waveform-bar">
            <svg
              ref={svgRef}
              className="waveform-svg"
              viewBox={`0 0 ${WF_W} ${WF_H}`}
              preserveAspectRatio="none"
              style={{ width: "100%", height: "100%", cursor: "pointer", overflow: "visible" }}
            />
          </div>

          {audioError && <div className="audio-error-inline">{audioError}</div>}
        </div>
      </div>

      {/* Recommendation Summary panel */}
      <aside className="player-summary-column">
        <div className="explanation-panel">
          <button
            className="explanation-header"
            type="button"
            onClick={() => setIsExplanationOpen((prev) => !prev)}
            aria-expanded={isExplanationOpen}
          >
            <span>Recommendation Summary</span>
            <span className="exp-toggle">{isExplanationOpen ? "−" : "+"}</span>
          </button>

          {isExplanationOpen && (
            <div className="explanation-body">
              {explanation ? (
                <>
                  {renderSection(
                    "Recommendation method",
                    <div className="exp-method-value" key="recommendation-method-value">
                      {formatReason(explanation.reason)}
                    </div>
                  )}
                  {renderSection("Genre", [
                    renderRow("Chosen genre", explanation.target_genre || "-", "chosen-genre"),
                    !isFirstTrack && renderRow("Genre anchor", explanation.baseline_genre || "-", "genre-anchor"),
                    !isFirstTrack && renderRow("Stayed on anchor", formatYesNo(explanation.did_stay), "stayed-on-anchor"),
                    !isFirstTrack && renderRow("Drift closeness", formatNumber(explanation.closeness_score), "drift-closeness"),
                  ])}
                  {!isFirstTrack &&
                    renderSection("Exploration",
                      renderRow("Mode", formatMode(explanation.surprise_used), "exploration-mode")
                    )}
                  {explanation.raw_slider_inputs &&
                    renderSection("Your controls", renderSliderRows(explanation.raw_slider_inputs))}
                  {!isFirstTrack && explanation.normalised_weights &&
                    Object.keys(explanation.normalised_weights).length > 0 &&
                    renderSection("Applied weighting", renderNumberRows(explanation.normalised_weights))}
                  {!isFirstTrack && explanation.score_breakdown &&
                    renderSection("Feature match scores", renderNumberRows(explanation.score_breakdown))}
                  {!isFirstTrack && explanation.contributions &&
                    renderSection("Weighted feature influence", renderNumberRows(explanation.contributions))}
                  {isFirstTrack && (
                    <div className="exp-note">
                      Similarity-based and exploration controls apply from the
                      next recommendation onward.
                    </div>
                  )}
                </>
              ) : (
                <div className="exp-placeholder">
                  Explanation will appear here after first track.
                </div>
              )}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}

export default NowPlaying;
