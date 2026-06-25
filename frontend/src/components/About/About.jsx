import React from "react";
import "./About.css";

/**
 * About Component
 * ---------------
 * Explains the purpose, controls, recommendation logic,
 * interface structure, and research context of Unstuck.fm.
 *
 * Design intent:
 * - Embedded directly into the page background, not inside a floating box.
 * - Scrollable at page level for longer explanatory text.
 * - Written for both first-time users and anyone exploring the project.
 */

export default function About() {
  return (
    <section className="about-page">
      <div className="about-content">
        <h1 className="about-page-title">About Unstuck.fm</h1>

        <section className="about-section">
          <h2 className="about-main-title">Unstuck.fm</h2>
          <p className="about-subtitle">
            An Explainable Hybrid Recommender for Music Discovery Using Metadata
            and Audio Features
          </p>

          <p className="about-paragraph">
            Unstuck.fm is a transparent next-track music recommender built for
            guided discovery. Rather than hiding its behaviour behind a
            black-box feed, it exposes the basis of recommendation and allows
            the listener to influence how the next track should relate to the
            current one.
          </p>
        </section>

        <section className="about-section">
          <h3 className="about-section-title">Recommendation logic</h3>
          <p className="about-paragraph">
            The system combines metadata and audio-feature similarity using
            openly licensed music. Its aim is not rigid matching, nor novelty
            for its own sake, but recommendation that remains legible,
            steerable, and open to discovery. In that sense, Unstuck.fm is
            neither a search engine nor an opaque autoplay mechanism. It is an
            instrument for steering the next transition.
          </p>
        </section>

        <section className="about-section">
          <h3 className="about-section-title">Interface overview</h3>
          <p className="about-paragraph">
            The <strong>Controls</strong> tab is where the listener shapes the
            next recommendation. The <strong>Player</strong> handles full
            playback with a custom waveform and the recommendation summary that
            breaks down how and why each track gets recommended.
            The <strong>History</strong> view allows the listening path to be
            revisited as a sequence of transitions rather than isolated
            selections. The <strong>About</strong> tab explains the wider
            purpose and recommendation logic behind Unstuck.fm.
          </p>
        </section>

        <section className="about-section">
          <h3 className="about-section-title">Controls tab</h3>
          <p className="about-paragraph">
            The settings in the <strong>Controls</strong> tab are similarity
            controls, not direct commands. They shape how closely the next track
            should resemble the current one, not what it should sound like.
            Start by selecting a <strong>Genre Preset</strong> to anchor the
            session's starting genre. The <strong>Genre Navigation</strong>{" "}
            slider then controls whether the system stays within that genre or
            drifts toward one that shares similar tags and characteristics. The
            Similarity Preferences sliders (<strong>Energy</strong>,{" "}
            <strong>Tags</strong>, <strong>Rhythm</strong>, and{" "}
            <strong>Timbre</strong>) adjust how much each dimension influences
            which track comes next. The <strong>Surprise</strong> toggle
            introduces more varied selection from the top-ranked candidates
            rather than always picking the closest match.
          </p>
        </section>

        <section className="about-section">
          <h3 className="about-section-title">
            Reading the recommendation summary
          </h3>
          <p className="about-paragraph">
            The recommendation summary makes each recommendation transparent.
            It distinguishes between the raw control values selected
            by the listener and the normalised weighting actually used by the
            model. It also shows how the genre decision was resolved and how the
            different similarity layers contributed to the final recommendation.
          </p>
        </section>

        <section className="about-section">
          <h3 className="about-section-title">Open music sources</h3>
          <p className="about-paragraph">
            Unstuck.fm is built using openly licensed music from sources such as
            Jamendo and the Internet Archive. This supports a more inspectable
            and ethically grounded recommendation environment while aligning the
            system with open cultural material rather than closed commercial
            catalogues.
          </p>
        </section>

        <section className="about-section about-section-last">
          <h3 className="about-section-title">Research context</h3>
          <p className="about-paragraph">
            Unstuck.fm was developed as a computer science research project
            exploring explainable, user-steerable hybrid recommendation for
            music discovery.
          </p>
        </section>
      </div>
    </section>
  );
}