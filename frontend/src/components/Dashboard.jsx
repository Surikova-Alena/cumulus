import React, { useState } from 'react';
import { api } from '../api/client';

function fmtSize(bytes) {
  if (bytes > 1e9) return (bytes / 1e9).toFixed(1);
  if (bytes > 1e6) return (bytes / 1e6).toFixed(1);
  return (bytes / 1e3).toFixed(0);
}
function fmtUnit(bytes) {
  if (bytes > 1e9) return 'ГБ';
  if (bytes > 1e6) return 'МБ';
  return 'КБ';
}

export default function Dashboard({ files, folders, reload, reloadFolders, goto }) {
  const [sorting, setSorting] = useState(false);
  const totalSize = files.reduce((s, f) => s + (f.size || 0), 0);
  const images = files.filter((f) => f.type === 'image').length;
  const videos = files.filter((f) => f.type === 'video').length;
  const recent = [...files].slice(0, 8);
  const unsorted = files.filter((f) => f.folder === '/').length;

  const runSort = async () => {
    setSorting(true);
    try { await api.autosort(); await reloadFolders(); reload(); } finally { setSorting(false); }
  };

  return (
    <div className="fade">
      <div className="stat-row">
        <div className="stat glass">
          <div className="k">Всего файлов</div>
          <div className="v">{files.length}</div>
          <div className="spark" />
        </div>
        <div className="stat glass">
          <div className="k">Занято</div>
          <div className="v">{fmtSize(totalSize)}<small>{fmtUnit(totalSize)}</small></div>
          <div className="spark" />
        </div>
        <div className="stat glass">
          <div className="k">Фото / Видео</div>
          <div className="v">{images}<small>/ {videos}</small></div>
          <div className="spark" />
        </div>
        <div className="stat glass">
          <div className="k">Папок</div>
          <div className="v">{folders.length}</div>
          <div className="spark" />
        </div>
      </div>

      <div style={{ display: 'flex', gap: 16, marginTop: 16, alignItems: 'stretch' }}>
        <div className="panel glass" style={{ flex: 1 }}>
          <h3>Недавнее</h3>
          {recent.length === 0
            ? <div className="empty">Загрузите фото или видео в «Хранилище».</div>
            : <div className="strip">
                {recent.map((f) => (
                  <div key={f.id} className="rc" onClick={() => goto('storage')} style={{ cursor: 'pointer' }}>
                    <div className="thumb">
                      {f.type === 'image' ? <img src={api.rawUrl(f.id)} alt={f.name} loading="lazy" />
                                          : <span style={{ fontSize: 26, opacity: 0.5 }}>{f.type === 'video' ? '🎬' : '📄'}</span>}
                    </div>
                    <div className="nm">{f.name}</div>
                  </div>
                ))}
              </div>}
        </div>

        <div className="panel glass" style={{ width: 280, display: 'flex', flexDirection: 'column' }}>
          <h3>Авто-раскладка</h3>
          <p style={{ fontSize: 13, color: 'var(--ink-2)', lineHeight: 1.6, marginBottom: 16 }}>
            {unsorted > 0
              ? `${unsorted} файлов ещё не разложены. Модель распределит их по категориям.`
              : 'Все файлы разложены по категориям.'}
          </p>
          <button className="run" style={{ marginTop: 'auto' }} onClick={runSort} disabled={sorting || unsorted === 0}>
            {sorting ? <span className="spin" /> : 'Разобрать'}
          </button>
        </div>
      </div>
    </div>
  );
}
