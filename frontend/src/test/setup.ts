import '@testing-library/jest-dom/vitest';
import React from 'react';
import { vi } from 'vitest';

// Mock Chart.js React wrappers and Leaflet in jsdom unit tests so DOM invariants
// can be verified cleanly without browser Canvas/WebGL layout engines.
vi.mock('react-chartjs-2', () => ({
  Line: () => React.createElement('div', { 'data-testid': 'chart-line' }),
  Bar: () => React.createElement('div', { 'data-testid': 'chart-bar' }),
}));

vi.mock('leaflet', () => ({
  default: {
    map: () => ({
      setView: vi.fn(),
      remove: vi.fn(),
    }),
    tileLayer: () => ({ addTo: vi.fn() }),
    layerGroup: () => ({
      addTo: vi.fn().mockReturnThis(),
      clearLayers: vi.fn(),
    }),
    circle: () => ({ addTo: vi.fn() }),
    circleMarker: () => ({
      addTo: vi.fn().mockReturnThis(),
      bindPopup: vi.fn(),
      openPopup: vi.fn(),
      on: vi.fn(),
    }),
  },
}));
