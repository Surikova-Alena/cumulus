import React, { useState } from 'react';
import { api } from '../api/client';
import Preview from './Preview';

const ROOT = '/';

function FileCard({ f, onOpen, onDelete }) {
  const isImg = f.type === 'image';
  return (
    <div className="fcard fade" onClick={() => onOpen(f)}>
      <button className="del" title="Удалить" onClick={(e) => { e.stopPropagation(); onDelete(f); }}>✕</button>
      <div className="thumb">
        {isImg ? <img src={api.rawUrl(f.id)} alt={f.name} loading="lazy" />
               : <span className="ph">{f.type === 'video' ? '🎬' : '📄'}</span>}
      </div>
      <div className="meta">
        <div className="fn">{f.name}</div>
        {f.tags?.length > 0 && (
          <div className="tags">
            {f.tags.slice(0, 4).map((t) => (
              <span key={t.id} className={`chip-tag ${t.source === 'manual' ? 'm' : ''}`}>{t.label}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function Storage({ files, folders, groups, query, reload, reloadFolders }) {
  const [drag, setDrag] = useState(false);
  const [active, setActive] = useState('all');
  const [preview, setPreview] = useState(null);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState('');

  const doUpload = async (list) => {
    for (const file of list) await api.upload(file, active === 'all' ? ROOT : active);
    reload();
  };
  const onDrop = (e) => { e.preventDefault(); setDrag(false); doUpload(e.dataTransfer.files); };

  const inFolder = active === 'all' ? files : files.filter((f) => f.folder === active);
  const q = (query || '').toLowerCase();
  const filtered = q
    ? inFolder.filter((f) => f.name.toLowerCase().includes(q) || f.tags?.some((t) => t.label.toLowerCase().includes(q)))
    : inFolder;
  const count = (name) => (name === 'all' ? files.length : files.filter((f) => f.folder === name).length);

  const del = async (f) => { await api.remove(f.id); setPreview(null); reload(); };
  const move = async (f, folder) => { await api.moveFile(f.id, folder); setPreview(null); reload(); };

  const addFolder = async () => {
    if (!newName.trim()) return;
    await api.createFolder(newName.trim()); setNewName(''); setCreating(false); reloadFolders();
  };
  const delFolder = async (id) => { await api.deleteFolder(id); reloadFolders(); reload(); };

  const grouped = {}; const ungrouped = [];
  folders.forEach((f) => { if (f.group_id) (grouped[f.group_id] ??= []).push(f); else ungrouped.push(f); });

  return (
    <div className="fade">
      <div className="folders">
        <button className={`fpill ${active === 'all' ? 'on' : ''}`} onClick={() => setActive('all')}>
          Все <span className="cnt">{count('all')}</span>
        </button>
        {ungrouped.map((f) => (
          <button key={f.id} className={`fpill ${active === f.name ? 'on' : ''}`} onClick={() => setActive(f.name)}>
            {f.name} <span className="cnt">{count(f.name)}</span>
            <span className="x" onClick={(e) => { e.stopPropagation(); delFolder(f.id); }}>✕</span>
          </button>
        ))}
        {groups.map((g) => grouped[g.id] && (
          <React.Fragment key={g.id}>
            {grouped[g.id].map((f) => (
              <button key={f.id} className={`fpill ${active === f.name ? 'on' : ''}`} onClick={() => setActive(f.name)}>
                {f.name} <span className="cnt">{count(f.name)}</span>
                <span className="x" onClick={(e) => { e.stopPropagation(); delFolder(f.id); }}>✕</span>
              </button>
            ))}
          </React.Fragment>
        ))}
        {creating
          ? <span style={{ display: 'inline-flex', gap: 6 }}>
              <input className="mini" autoFocus value={newName} placeholder="Имя папки"
                     onChange={(e) => setNewName(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && addFolder()} />
              <button className="btn sm" onClick={addFolder}>OK</button>
              <button className="btn sm" onClick={() => { setCreating(false); setNewName(''); }}>✕</button>
            </span>
          : <button className="fpill" onClick={() => setCreating(true)}>＋ Папка</button>}
      </div>

      <div className={`drop ${drag ? 'drag' : ''}`}
           onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
           onDragLeave={() => setDrag(false)} onDrop={onDrop}
           onClick={() => document.getElementById('fileinput').click()}>
        <strong>Прикрепить файл</strong> — нажмите или перетащите{active !== 'all' && <> · в «{active}»</>}
        <input id="fileinput" type="file" multiple hidden onChange={(e) => doUpload(e.target.files)} />
      </div>

      {filtered.length === 0
        ? <div className="empty">{active === 'all' ? 'Здесь пока пусто. Загрузите фото или видео.' : 'В этой папке пока пусто.'}</div>
        : <div className="grid">{filtered.map((f) => <FileCard key={f.id} f={f} onOpen={setPreview} onDelete={del} />)}</div>}

      <Preview file={preview} folders={folders} onClose={() => setPreview(null)} onMove={move} onDelete={del} />
    </div>
  );
}
