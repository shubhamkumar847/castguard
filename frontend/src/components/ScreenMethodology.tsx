import { Compass, ShieldCheck, Users } from 'lucide-react';

export function ScreenMethodology() {
  return (
    <div className="sci-shell">
      <section className="card" aria-label="Golden rule and scope boundaries">
        <div className="sci-card-head">
          <h2>
            <Compass size={19} aria-hidden="true" /> Screen 4 — Methodology, Scope &amp; Users
          </h2>
        </div>

        <div className="notice-banner" role="note">
          <div>
            <strong>Golden Rule:</strong> Every user already has a rainfall forecast and needs to
            know how much to trust it. <strong>CASTGUARD never produces a rainfall forecast.</strong>{' '}
            Low forecast-bust risk does <strong>not</strong> mean low flood risk.
          </div>
        </div>

        <div className="two-col-cards">
          <div className="subpanel subpanel--do">
            <h3>What CASTGUARD Does</h3>
            <ul className="reason-plain-list">
              <li>Assesses forecast reliability &amp; disagreement within validated scope.</li>
              <li>Issues deterministic ABSTAIN whenever a validated model is unavailable.</li>
              <li>Surfaces UTC + IST validity windows, point coordinates, and raw provenance.</li>
              <li>Supports disaster/hydrology officials working alongside IMD &amp; CWC bulletins.</li>
            </ul>
          </div>

          <div className="subpanel subpanel--dont">
            <h3>What CASTGUARD Does NOT Do (Claim Firewall)</h3>
            <ul className="reason-plain-list">
              <li>Does NOT predict rainfall amounts, flood probability, water level, or inundation.</li>
              <li>Does NOT replace official IMD weather warnings or CWC flood bulletins.</li>
              <li>Does NOT claim a single 0.25° cell is a Teesta basin average.</li>
              <li>Does NOT publish numeric P(BUST) until a calibrated model is validated.</li>
              <li>Out of scope: aviation operations &amp; direct general-public alerting.</li>
            </ul>
          </div>
        </div>
      </section>

      <section className="card" aria-label="Reliability badge decision table">
        <div className="sci-card-head">
          <h2>
            <ShieldCheck size={19} aria-hidden="true" /> Reliability Decision Table (§3 Semantics)
          </h2>
        </div>

        <div className="table-wrap">
          <table className="sci-table">
            <thead>
              <tr>
                <th>Condition</th>
                <th>Triple-Encoded Badge</th>
                <th>Meaning Shown to User</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Validated model + low P(BUST)</td>
                <td>
                  <span className="state-pill state-pill--compact state-pill--TRUST">
                    ✓ No elevated bust signal
                  </span>
                </td>
                <td>Within validated scope, no elevated error signal detected.</td>
              </tr>
              <tr>
                <td>Validated model + high P(BUST)</td>
                <td>
                  <span className="state-pill state-pill--compact state-pill--CAUTION">
                    ⚠ CAUTION
                  </span>
                </td>
                <td>Elevated risk of large forecast error — verify with IMD observations before acting.</td>
              </tr>
              <tr>
                <td>p_bust is null / unvalidated / out of scope / synthetic demo</td>
                <td>
                  <span className="state-pill state-pill--compact state-pill--ABSTAIN">
                    – ABSTAIN
                  </span>
                </td>
                <td>Reliability not assessed, paired with an explicit non-validation reason.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="card" aria-label="Intended user tiers">
        <div className="sci-card-head">
          <h2>
            <Users size={19} aria-hidden="true" /> User Tiers &amp; Non-Users
          </h2>
        </div>

        <div className="table-wrap">
          <table className="sci-table">
            <thead>
              <tr>
                <th>Tier</th>
                <th>User Group</th>
                <th>UI Role</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Primary</td>
                <td>District DM / EOC officers (Teesta / Jalpaiguri)</td>
                <td>Officer View reliability check, UTC+IST valid window &amp; provenance</td>
              </tr>
              <tr>
                <td>Primary</td>
                <td>Water-resource / barrage operators</td>
                <td>Upstream point reliability signal + clear lead time (+3 to +27 h)</td>
              </tr>
              <tr>
                <td>Primary</td>
                <td>State DM / flood-cell hydrologists (CWC, I&amp;W)</td>
                <td>Hydrologist View, Case History audit, QC flags &amp; SHA-256 lineage</td>
              </tr>
              <tr>
                <td>Secondary</td>
                <td>NGO / panchayat responders &amp; logistics</td>
                <td>Mobile-first plain language &amp; Bengali/Hindi/Nepali drafts</td>
              </tr>
              <tr>
                <td>Future</td>
                <td>Agromet advisory &amp; researchers</td>
                <td>Location checks (when validated) &amp; reproducibility status</td>
              </tr>
              <tr>
                <td>Not Users</td>
                <td>General public directly / Aviation pilots</td>
                <td>General public uses IMD/CWC directly; aviation strictly out of scope</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
