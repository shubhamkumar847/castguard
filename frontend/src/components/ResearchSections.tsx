import { ArrowUp } from 'lucide-react';

export function ResearchSections() {
  return (
    <>
      <section className="research-section chapter" id="method" aria-labelledby="method-title">
        <div className="chapter-topline">
          <p className="kicker">02 / Model Specification</p>
          <span>RESEARCH TARGET · NOT A RESULT</span>
        </div>

        <div className="section-intro">
          <h2 className="section-title" id="method-title">
            Predict the error event.
            <br />
            Not the atmosphere.
          </h2>
          <div className="section-text">
            <p>
              CASTGUARD estimates the calibrated probability that a forecast’s later verified
              error exceeds a defined threshold. It complements existing numerical weather
              prediction (NWP) products rather than generating new weather fields.
            </p>
            <p>
              Before model training is authorized, the team must freeze geographic scope, product
              version, variable, statistic, verification source, error metric, and a sourced
              threshold.
            </p>
          </div>
        </div>

        <div className="equation">
          <div className="equation-label">
            TARGET DEFINITION
            <br />
            MODEL_SPECIFICATION.md
          </div>
          <div className="formula">
            BUST = 𝟙[ error(F(t₀), Y) &gt; τ ]
            <small>
              F(t₀) = forecast at issue time · Y = later verification (excluded from t₀ scoring)
              <br />
              τ = threshold(variable, statistic, scope) · Target: calibrated P(BUST)
            </small>
          </div>
        </div>

        <div className="method-grid">
          <div>
            <h3 className="ledger-title">01 / BASELINE LADDER</h3>
            <ol className="research-list">
              <li>
                <span>01</span>
                <span>Climatology or historical error-event rate.</span>
              </li>
              <li>
                <span>02</span>
                <span>Forecast-error persistence / recent skill baseline.</span>
              </li>
              <li>
                <span>03</span>
                <span>Logistic regression or calibrated tree using issue-time features.</span>
              </li>
              <li>
                <span>04</span>
                <span>
                  Reliability model with ensemble spread, disagreement, regime distance,
                  missingness, and provenance.
                </span>
              </li>
            </ol>
          </div>

          <div>
            <h3 className="ledger-title">02 / CAUSALITY &amp; LEAKAGE CONTROLS</h3>
            <ol className="research-list">
              <li>
                <span>t₀</span>
                <span>Seal every scoring feature at forecast issue time.</span>
              </li>
              <li>
                <span>Y</span>
                <span>Use later verification only for labels and post-hoc evaluation.</span>
              </li>
              <li>
                <span>→</span>
                <span>Split chronologically and evaluate event-held-out generalizations.</span>
              </li>
              <li>
                <span>Ø</span>
                <span>ABSTAIN withholds probability; it is never treated as 0% bust risk.</span>
              </li>
            </ol>
          </div>
        </div>

        <div className="model-gate">
          <p className="gate-title">Model training is not authorized.</p>
          <p className="gate-meta">
            SCOPE FREEZE REQUIRED BEFORE TRAINING
            <br />
            LIVE INGESTION: NOT_AUTHORIZED · CURRENT SCORER: DETERMINISTIC SAFETY DEMO
          </p>
        </div>
      </section>

      <section
        className="research-section chapter"
        id="evaluation"
        aria-labelledby="evaluation-title"
      >
        <div className="chapter-topline">
          <p className="kicker">03 / Planned Evaluation Protocol</p>
          <span>SPECIFIED · NOT MEASURED</span>
        </div>

        <div className="section-intro">
          <h2 className="section-title" id="evaluation-title">
            Calibration before
            <br />
            confidence.
          </h2>
          <div className="section-text">
            <p>
              A working software interface cannot establish forecast skill. Scientific claims remain
              blocked until an authorized historical dataset, frozen scope, and chronological test
              split are verified.
            </p>
          </div>
        </div>

        <div className="evaluation-grid">
          <div>
            <h3 className="ledger-title">REQUIRED EVALUATION DIMENSIONS</h3>
            <div className="metric-index">
              <span>Reliability diagrams</span>
              <span>Brier score</span>
              <span>Log loss</span>
              <span>Calibration error</span>
              <span>Discrimination</span>
              <span>Coverage</span>
              <span>Abstention rate</span>
              <span>Review burden</span>
            </div>
          </div>

          <div>
            <h3 className="ledger-title">KNOWN PROTOTYPE BOUNDARIES</h3>
            <ol className="research-list">
              <li>
                <span>01</span>
                <span>
                  Synthetic replay cases prove software-path behavior only, not empirical skill.
                </span>
              </li>
              <li>
                <span>02</span>
                <span>
                  Trajectory context panels use illustrative history until multi-cycle APIs exist.
                </span>
              </li>
              <li>
                <span>03</span>
                <span>
                  CASTGUARD complements official warnings and never issues flood advisories.
                </span>
              </li>
            </ol>
          </div>
        </div>
      </section>

      <section className="research-section chapter" id="sources" aria-labelledby="sources-title">
        <div className="chapter-topline">
          <p className="kicker">04 / Sources &amp; Governance</p>
          <span>TEAM HEXARK · PARADIGM SHIFT 2026</span>
        </div>

        <div className="sources-grid">
          <div>
            <h2 className="section-title" id="sources-title" style={{ fontSize: '40px' }}>
              Evidence-gated by design.
            </h2>
            <p className="section-text" style={{ marginTop: '16px' }}>
              Every figure, contract, and UI state traces back to versioned repository artifacts
              under <code>.brain/</code>, <code>backend/</code>, and <code>frontend/</code>.
            </p>
          </div>

          <ol className="research-list">
            <li>
              <span>01</span>
              <span>
                <strong>v1 Contracts:</strong> <code>.brain/.work/contracts/v1/</code>
              </span>
            </li>
            <li>
              <span>02</span>
              <span>
                <strong>Model Spec &amp; Protocol:</strong>{' '}
                <code>.brain/model/MODEL_SPECIFICATION.md</code>
              </span>
            </li>
            <li>
              <span>03</span>
              <span>
                <strong>Frontend Owner:</strong> Aditya · Branch{' '}
                <code>feature/aditya-frontend-ui</code> (Phase P4)
              </span>
            </li>
          </ol>
        </div>
      </section>

      <footer className="final-word">
        <p className="final-quote">
          Forecasts describe a possibility.
          <br />
          Reliability needs evidence.
        </p>

        <div className="final-actions">
          <a href="#data">RETURN TO DATA WORKSPACE ↑</a>
          <a href="#overview">
            BACK TO TOP <ArrowUp size={13} aria-hidden="true" />
          </a>
        </div>

        <div className="footer-wordmark" aria-hidden="true">
          CASTGUARD
        </div>

        <div className="footer-bottom">
          <span>
            CASTGUARD complements official forecasts and hydrological warnings. Future
            verification is used solely for post-hoc evaluation and never enters t0 scoring.
          </span>
          <span className="mono">Branch: feature/aditya-frontend-ui · Owner: Aditya (P4)</span>
        </div>
      </footer>
    </>
  );
}
