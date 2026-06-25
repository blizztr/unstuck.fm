import React, { useState } from "react";

// Components
import Controls from "./components/Controls/Controls";
import NowPlaying from "./components/NowPlaying/NowPlaying";
import History from "./components/History/History";
import About from "./components/About/About";

// Backend API
import { playFirst, nextTrack } from "./api/tracks";

// Global styles
import "./styles/global.css";

// Assets
import logo from "./assets/logo.png";

function App() {
  // ------------------------------------------------------------
  // Recommendation history settings
  // ------------------------------------------------------------
  const HISTORY_LIMIT = 15;
  const RECENCY_WINDOW = 10;

  // ------------------------------------------------------------
  // UI state
  // ------------------------------------------------------------
  const [activeTab, setActiveTab] = useState("controls");

  // ------------------------------------------------------------
  // Recommendation state
  // ------------------------------------------------------------
  const [currentTrack, setCurrentTrack] = useState(null);
  const [lastExplanation, setLastExplanation] = useState(null);
  const [navigationHistory, setNavigationHistory] = useState([]);
  const [recencyContext, setRecencyContext] = useState([]);

  // ------------------------------------------------------------
  // Controls state
  // ------------------------------------------------------------
  const [preset, setPreset] = useState(null);
  const [genre, setGenre] = useState(50);

  const [hybridWeights, setHybridWeights] = useState({
    timbre: 35,
    rhythm: 20,
    energy: 20,
    tags: 25,
  });

  const [surprise, setSurprise] = useState(false);

  // ------------------------------------------------------------
  // PLAY
  // ------------------------------------------------------------
  async function handlePlay() {
    try {
      if (!currentTrack) {
        const data = await playFirst(preset, genre, hybridWeights, surprise);

        const trackObj = data.track || data;
        const explanation = data.explanation || null;

        setCurrentTrack(trackObj);
        setLastExplanation(explanation);
        setActiveTab("player");
        return;
      }
    } catch (err) {
      console.error("Play error:", err);
    }
  }

  // ------------------------------------------------------------
  // NEXT TRACK
  // ------------------------------------------------------------
  async function handleNext() {
    if (!currentTrack) return;

    try {
      const updatedNavigationHistory = [
        ...navigationHistory,
        { track: currentTrack, explanation: lastExplanation },
      ].slice(-HISTORY_LIMIT);

      const updatedRecencyContext = [
        ...recencyContext,
        currentTrack.track_id,
      ].slice(-RECENCY_WINDOW);

      const recentIds = [...updatedRecencyContext].reverse();

      const data = await nextTrack(
        currentTrack.track_id,
        preset,
        genre,
        hybridWeights,
        surprise,
        recentIds
      );

      const nextObj = data.track || data;
      const explanation = data.explanation || null;

      setNavigationHistory(updatedNavigationHistory);
      setRecencyContext(updatedRecencyContext);
      setCurrentTrack(nextObj);
      setLastExplanation(explanation);
    } catch (err) {
      console.error("Next Track error:", err);
    }
  }

  // ------------------------------------------------------------
  // PREVIOUS
  // ------------------------------------------------------------
  function handlePrevious() {
    if (navigationHistory.length === 0) return;

    const lastEntry = navigationHistory[navigationHistory.length - 1];
    const newNavigationHistory = navigationHistory.slice(
      0,
      navigationHistory.length - 1
    );

    setNavigationHistory(newNavigationHistory);
    setCurrentTrack(lastEntry.track);
    setLastExplanation(lastEntry.explanation);
  }

  // ------------------------------------------------------------
  // HISTORY SELECTION
  // ------------------------------------------------------------
  // Restores a previously visited track from the History tab.
  // This is a navigation/replay action, not a new recommendation event,
  // so it must NOT append a new history entry.
  function handleSelectHistoryTrack(track, explanation = null) {
    setCurrentTrack(track);
    setLastExplanation(explanation);
  }

  // ------------------------------------------------------------
  // Hybrid slider update helper
  // ------------------------------------------------------------
  function handleWeightChange(key, value) {
    setHybridWeights((prev) => ({
      ...prev,
      [key]: Number(value),
    }));
  }

  return (
    <div className="app-root">
      <div className="app-shell">
        {/* Top logo area */}
        <div className="app-top-logo">
          <img src={logo} alt="Unstuck.fm Logo" className="app-logo" />
        </div>

        {/* Left navigation tabs */}
        <aside className="app-sidebar">
          <button
            type="button"
            className={activeTab === "controls" ? "sidebar-tab active" : "sidebar-tab"}
            onClick={() => setActiveTab("controls")}
          >
            Controls
          </button>

          <button
            type="button"
            className={activeTab === "player" ? "sidebar-tab active" : "sidebar-tab"}
            onClick={() => setActiveTab("player")}
          >
            Player
          </button>

          <button
            type="button"
            className={activeTab === "history" ? "sidebar-tab active" : "sidebar-tab"}
            onClick={() => setActiveTab("history")}
          >
            History
          </button>

          <button
            type="button"
            className={activeTab === "about" ? "sidebar-tab active" : "sidebar-tab"}
            onClick={() => setActiveTab("about")}
          >
            About
          </button>
        </aside>

        {/* Main centre content */}
        <main className="app-main-content">
          {/* Controls */}
          <div
            style={{
              display: activeTab === "controls" ? "flex" : "none",
              width: "100%",
              height: "100%",
              justifyContent: "center",
              alignItems: "center",
            }}
          >
            <Controls
              preset={preset}
              setPreset={setPreset}
              genre={genre}
              setGenre={setGenre}
              hybridWeights={hybridWeights}
              onWeightChange={handleWeightChange}
              surprise={surprise}
              setSurprise={setSurprise}
            />
          </div>

          {/* Player */}
          <div
            style={{
              display: activeTab === "player" ? "flex" : "none",
              width: "100%",
              height: "100%",
              justifyContent: "center",
              alignItems: "center",
            }}
          >
            <NowPlaying
              track={currentTrack}
              explanation={lastExplanation}
              onPlay={handlePlay}
              onNext={handleNext}
              onPrevious={handlePrevious}
              hasPrevious={navigationHistory.length > 0}
              hasTrack={!!currentTrack}
            />
          </div>

          {/* History */}
          <div
            style={{
              display: activeTab === "history" ? "flex" : "none",
              width: "100%",
              height: "100%",
              justifyContent: "center",
              alignItems: "center",
            }}
          >
            <History
              currentTrack={currentTrack}
              navigationHistory={navigationHistory}
              onSelectHistoryTrack={handleSelectHistoryTrack}
            />
          </div>

          {/* About */}
          <div
            style={{
              display: activeTab === "about" ? "flex" : "none",
              width: "100%",
              height: "100%",
              justifyContent: "center",
              alignItems: "center",
            }}
          >
            <About />
          </div>
        </main>
      </div>
    </div>
  );
}

export default App;
