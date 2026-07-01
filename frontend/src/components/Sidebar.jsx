import React from 'react';

const NAV = [
  { id: 'home',     label: 'Обзор' },
  { id: 'storage',  label: 'Хранилище' },
  { id: 'analysis', label: 'Анализ' },
  { id: 'models',   label: 'Модели' },
];

function fmtSize(bytes) {
  if (bytes > 1e9) return (bytes / 1e9).toFixed(1) + ' ГБ';
  if (bytes > 1e6) return (bytes / 1e6).toFixed(1) + ' МБ';
  return (bytes / 1e3).toFixed(0) + ' КБ';
}

export default function Sidebar({ view, setView, used }) {
  const cap = 5e9;
  const pct = Math.min(100, (used / cap) * 100);
  return (
    <aside className="side glass">
      <div className="wordmark">
        <div className="glyph" />
        <h1>Cumulus</h1>
      </div>
      {NAV.map((n) => (
        <button key={n.id} className={`nav-item ${view === n.id ? 'on' : ''}`} onClick={() => setView(n.id)}>
          {n.label}
        </button>
      ))}
      <div className="side-foot">
        <div className="meter-label">
          <span>Хранилище</span><span>{fmtSize(used)}</span>
        </div>
        <div className="meter"><span style={{ width: `${pct}%` }} /></div>
      </div>
    </aside>
  );
}
