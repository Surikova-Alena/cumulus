const BASE = import.meta.env.VITE_API ?? 'http://localhost:8000';

async function j(res) {
  if (!res.ok) throw new Error((await res.text()) || res.statusText);
  return res.json();
}

export const api = {
  base: BASE,

  listFiles: (q = '') =>
    fetch(`${BASE}/api/files${q ? `?q=${encodeURIComponent(q)}` : ''}`).then(j),

  upload: (file, folder = '/') => {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('folder', folder);
    return fetch(`${BASE}/api/files`, { method: 'POST', body: fd }).then(j);
  },

  remove: (id) =>
    fetch(`${BASE}/api/files/${id}`, { method: 'DELETE' }).then(j),

  addTag: (id, label) =>
    fetch(`${BASE}/api/files/${id}/tags`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ label }),
    }).then(j),

  rawUrl: (id) => `${BASE}/api/files/${id}/raw`,

  models: () => fetch(`${BASE}/api/cv/models`).then(j),

  runCV: (payload) =>
    fetch(`${BASE}/api/cv/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }).then(j),

  outputUrl: (path) => `${BASE}${path}`,

  listFolders: () => fetch(`${BASE}/api/folders`).then(j),
  createFolder: (name, group_id = null) =>
    fetch(`${BASE}/api/folders`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, group_id }),
    }).then(j),
  renameFolder: (id, name) =>
    fetch(`${BASE}/api/folders/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    }).then(j),
  deleteFolder: (id) =>
    fetch(`${BASE}/api/folders/${id}`, { method: 'DELETE' }).then(j),

  listGroups: () => fetch(`${BASE}/api/folders/groups`).then(j),
  createGroup: (name) =>
    fetch(`${BASE}/api/folders/groups`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    }).then(j),
  deleteGroup: (id) =>
    fetch(`${BASE}/api/folders/groups/${id}`, { method: 'DELETE' }).then(j),

  moveFile: (id, folder) =>
    fetch(`${BASE}/api/files/${id}/move`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ folder }),
    }).then(j),
  autosort: () =>
    fetch(`${BASE}/api/folders/autosort`, { method: 'POST' }).then(j),

  trainedResults: () => fetch(`${BASE}/api/trained/results`).then(j),
  detResults: () => fetch(`${BASE}/api/trained/det_results`).then(j),
  classifyTrained: (id, model) =>
    fetch(`${BASE}/api/trained/classify/${id}${model ? `?model=${model}` : ''}`, { method: 'POST' }).then(j),
  detectTrained: (id, model) =>
    fetch(`${BASE}/api/trained/detect/${id}${model ? `?model=${model}` : ''}`, { method: 'POST' }).then(j),
};
