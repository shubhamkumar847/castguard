import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { ReliabilityResponse, ReliabilityState } from '../types/reliability';
import { formatPBust, formatUtcTimestamp } from '../utils/formatters';

interface BasinMapProps {
  response: ReliabilityResponse;
  allResponses?: ReliabilityResponse[];
  onSelectCase?: (caseId: string) => void;
  offlineGrid?: boolean;
}

const STATE_COLOR: Record<ReliabilityState, string> = {
  TRUST: '#10b981',
  CAUTION: '#f59e0b',
  ABSTAIN: '#a78bfa',
};

export function BasinMap({
  response,
  allResponses,
  onSelectCase,
  offlineGrid = false,
}: BasinMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || mapRef.current) {
      return;
    }

    try {
      const map = L.map(el, {
        center: [response.location.lat, response.location.lon],
        zoom: 8,
        zoomControl: true,
        attributionControl: !offlineGrid,
      });

      if (offlineGrid) {
        const OfflineGrid = L.GridLayer.extend({
          createTile(coords: L.Coords) {
            const tile = document.createElement('canvas');
            const size = this.getTileSize();
            tile.width = size.x;
            tile.height = size.y;
            const ctx = tile.getContext('2d');
            if (ctx) {
              ctx.fillStyle = '#0c1520';
              ctx.fillRect(0, 0, size.x, size.y);
              ctx.strokeStyle = 'rgba(56, 189, 248, 0.14)';
              ctx.lineWidth = 1;
              ctx.strokeRect(0, 0, size.x, size.y);
              ctx.strokeStyle = 'rgba(148, 163, 184, 0.07)';
              for (let step = 64; step < size.x; step += 64) {
                ctx.beginPath();
                ctx.moveTo(step, 0);
                ctx.lineTo(step, size.y);
                ctx.moveTo(0, step);
                ctx.lineTo(size.x, step);
                ctx.stroke();
              }
              ctx.fillStyle = 'rgba(148, 163, 184, 0.35)';
              ctx.font = '10px ui-monospace, monospace';
              ctx.fillText(`z${coords.z} (${coords.x},${coords.y})`, 8, 16);
            }
            return tile;
          },
        });
        new (OfflineGrid as unknown as new () => L.GridLayer)().addTo(map);
      } else {
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
          maxZoom: 18,
          attribution: '&copy; OpenStreetMap contributors',
        }).addTo(map);
      }

      const group = L.layerGroup().addTo(map);
      mapRef.current = map;
      layerRef.current = group;
    } catch {
      // Non-DOM / test environments without canvas layout gracefully skip Leaflet init.
    }

    return () => {
      try {
        mapRef.current?.remove();
      } catch {
        // Ignore cleanup error if renderer failed to initialize in headless/test DOM.
      }
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerRef.current;
    if (!map || !group) {
      return;
    }

    try {
      group.clearLayers();
      const itemsToPlot =
        allResponses && allResponses.length > 0 ? allResponses : [response];

      for (const item of itemsToPlot) {
        const isActive = item.case_id === response.case_id;
        const { lat, lon } = item.location;
        const color = STATE_COLOR[item.state];
        const pBust = formatPBust(item);

        if (isActive) {
          L.circle([lat, lon], {
            radius: 18000,
            color,
            fillColor: color,
            fillOpacity: 0.18,
            weight: 2,
            dashArray: item.state === 'ABSTAIN' ? '6 4' : undefined,
          }).addTo(group);
        }

        const marker = L.circleMarker([lat, lon], {
          radius: isActive ? 10 : 7,
          color: isActive ? '#f8fafc' : color,
          weight: isActive ? 2.5 : 1.5,
          fillColor: color,
          fillOpacity: isActive ? 0.95 : 0.72,
        }).addTo(group);

        marker.bindPopup(
          `<strong>${item.case_id ?? item.prediction_id}</strong><br/>` +
            `State: <strong>${item.state}</strong><br/>` +
            `P(BUST): ${pBust.display}<br/>` +
            `t0: ${formatUtcTimestamp(item.issue_time)}<br/>` +
            `Valid: ${formatUtcTimestamp(item.valid_time)}`,
        );

        if (onSelectCase) {
          marker.on?.('click', () => onSelectCase(item.case_id));
        }

        if (isActive) {
          marker.openPopup();
        }
      }

      map.setView([response.location.lat, response.location.lon], 8, { animate: false });
    } catch {
      // Keep UI functional even if Leaflet vector renderer is unavailable.
    }
  }, [response, allResponses, onSelectCase]);

  return (
    <article className="card" aria-label="Basin and coordinate reliability map">
      <div className="card__header">
        <div>
          <h2 className="card__title">Basin & Grid-Cell Reliability Map</h2>
          <p className="card__subtitle">
            Target point {response.location.lat.toFixed(2)}°N, {response.location.lon.toFixed(2)}°E
            (single-point prototype until basin polygons freeze at Gate 0)
          </p>
        </div>
      </div>

      <div
        ref={containerRef}
        className="map-frame"
        role="region"
        aria-label={`Leaflet map showing ${response.state} state at ${response.location.lat}, ${response.location.lon}`}
      />

      <div className="map-legend" aria-label="Map reliability state legend">
        <span className="legend-item">
          <span className="legend-dot" style={{ background: STATE_COLOR.TRUST }} />
          TRUST (solid circle)
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: STATE_COLOR.CAUTION }} />
          CAUTION (amber review zone)
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: STATE_COLOR.ABSTAIN }} />
          ABSTAIN (dashed boundary, score withheld)
        </span>
      </div>
    </article>
  );
}
