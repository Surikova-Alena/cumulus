import React from 'react';
import { api } from '../api/client';

const ROOT = '/';

export default function Preview({ file, folders, onClose, onMove, onDelete }) {
  if (!file) return null;
  const isImg = file.type === 'image';
  const opts = [ROOT, ...folders.map((f) => f.name)];
  return (
    <div className="modal-bg" onClick={onClose}>
      <div className="modal glass" onClick={(e) => e.stopPropagation()}>
        {isImg
          ? <img className="modal-media" src={api.rawUrl(file.id)} alt={file.name} />
          : file.type === 'video'
          ? <video className="modal-media" controls autoPlay src={api.rawUrl(file.id)} />
          : <div className="modal-media" style={{ padding: 80, textAlign: 'center', fontSize: 40 }}>📄</div>}
        <div className="modal-foot">
          <div>
            <div className="nm">{file.name}</div>
            <div className="mt">{(file.size / 1024).toFixed(0)} KB · {file.folder === ROOT ? 'без папки' : file.folder}</div>
          </div>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <select value={file.folder} onChange={(e) => onMove(file, e.target.value)}>
              {opts.map((o) => <option key={o} value={o}>{o === ROOT ? 'Без папки' : o}</option>)}
            </select>
            <button className="btn sm" style={{ color: 'var(--a-pink)' }} onClick={() => onDelete(file)}>Удалить</button>
            <button className="btn sm" onClick={onClose}>Закрыть</button>
          </div>
        </div>
      </div>
    </div>
  );
}
