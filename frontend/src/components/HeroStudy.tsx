import { useEffect, useRef } from 'react';
import { ArrowDown } from 'lucide-react';

interface HeroStudyProps {
  issueTime?: string;
  lat?: number;
  lon?: number;
}

export function HeroStudy({
  issueTime = '2026-01-10T00:00:00Z',
  lat = 26.5,
  lon = 88.7,
}: HeroStudyProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    let ctx: CanvasRenderingContext2D | null = null;
    try {
      ctx = canvas.getContext('2d');
    } catch {
      return;
    }
    if (!ctx) return;

    let raf = 0;
    let angle = 0;
    const reduced =
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

    const pts: Array<{ theta: number; phi: number }> = [];
    for (let i = 0; i < 420; i++) {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / 420);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;
      pts.push({ theta, phi });
    }

    const draw = () => {
      if (!ctx || !canvas) return;
      const w = canvas.width;
      const h = canvas.height;
      ctx.clearRect(0, 0, w, h);

      const cx = w * 0.58;
      const cy = h * 0.48;
      const r = Math.min(w, h) * 0.34;

      // Subtle orbital calibration rings
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(-0.42);
      ctx.strokeStyle = 'rgba(23, 0, 255, 0.2)';
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.ellipse(0, 0, r * 1.32, r * 0.36, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      for (const pt of pts) {
        const x3 = Math.sin(pt.phi) * Math.cos(pt.theta + angle);
        const y3 = Math.cos(pt.phi);
        const z3 = Math.sin(pt.phi) * Math.sin(pt.theta + angle);
        const depth = (z3 + 1.3) / 2.3;
        const px = cx + x3 * r;
        const py = cy + y3 * r;

        ctx.fillStyle = `rgba(23, 0, 255, ${(0.12 + depth * 0.72).toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(px, py, 1.1 + depth * 1.4, 0, Math.PI * 2);
        ctx.fill();
      }

      if (!reduced) {
        angle += 0.004;
        raf = requestAnimationFrame(draw);
      }
    };

    draw();
    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <section className="hero-section chapter" id="overview" aria-label="Project overview">
      <div className="hero-grid">
        <div className="hero-lead">
          <p className="kicker">00 / Atmospheric Context</p>
          <p>
            Weather models predict the atmosphere. <strong>CASTGUARD</strong> investigates when
            those forecasts deserve a second look before decisions are made.
          </p>
          <div className="hero-stamp">
            FORECAST RELIABILITY INTELLIGENCE · TEAM HEXARK
            <br />
            ISSUE TIME t0: {issueTime} · ADVISORY ONLY
          </div>
          <a className="hero-cta" href="#data">
            Explore the data <ArrowDown size={14} aria-hidden="true" />
          </a>
        </div>

        <div className="hero-figure-caption">
          FIG 00 — PROCEDURAL ENSEMBLE SHELL
          <br />
          Illustrative geometry of forecast dispersion and abstention bounds.
          <br />
          Not an atmospheric observation or live weather product.
        </div>
      </div>

      <div className="hero-canvas-wrap" aria-hidden="true">
        <canvas ref={canvasRef} className="hero-canvas" width={920} height={680} />
      </div>

      <div className="hero-wordmark" aria-hidden="true">
        CASTGUARD
      </div>

      <div className="hero-coordinates">
        {lat.toFixed(1)}° N / {lon.toFixed(1)}° E
        <br />
        SYNTHETIC REPLAY PROTOTYPE
      </div>

      <div className="hero-bottom">
        <span>CLIMATE &amp; HYDROLOGICAL RELIABILITY LAYER</span>
        <a href="#method">METHODOLOGY &amp; SAFETY GATES ↓</a>
      </div>
    </section>
  );
}
