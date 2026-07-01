import React, { useEffect, useState, useCallback, useRef } from 'react';
import { api } from './api/client';
import './styles/global.css';
import './styles/app.css';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import Storage from './components/Storage';
import Analysis from './components/Analysis';
import Models from './components/Models';

const TITLES = {
  home:     { t: 'Обзор',         s: 'Сводка по медиатеке и быстрые действия' },
  storage:  { t: 'Хранилище',     s: 'Файлы, папки и авто-раскладка' },
  analysis: { t: 'Smart Analysis', s: 'Анализ контента и сравнение архитектур' },
  models:   { t: 'Модели',        s: 'Обученные модели и их метрики' },
};

export default function App() {
  const [view, setView] = useState('home');
  const [files, setFiles] = useState([]);
  const [folders, setFolders] = useState([]);
  const [groups, setGroups] = useState([]);
  const [models, setModels] = useState({});
  const [query, setQuery] = useState('');

  const reload = useCallback(async () => { try { setFiles(await api.listFiles()); } catch {} }, []);
  const reloadFolders = useCallback(async () => { try { setFolders(await api.listFolders()); } catch {} }, []);
  const reloadGroups = useCallback(async () => { try { setGroups(await api.listGroups()); } catch {} }, []);

  useEffect(() => {
    reload(); reloadFolders(); reloadGroups();
    api.models().then(setModels).catch(() => {});
  }, [reload, reloadFolders, reloadGroups]);

  const used = files.reduce((s, f) => s + (f.size || 0), 0);
  const meta = TITLES[view];

  const scrollRef = useRef(null);
  useEffect(() => { if (scrollRef.current) scrollRef.current.scrollTop = 0; }, [view]);

  return (
    <>
      <div className="aurora">
        <div className="blob b1" /><div className="blob b2" /><div className="blob b3" /><div className="blob b4" />
      </div>
      <div className="grain" />

      <div className="app">
        <Sidebar view={view} setView={setView} used={used} />

        <main className="main">
          <div className="topbar glass">
            <div>
              <h2>{meta.t}</h2>
              <div className="sub">{meta.s}</div>
            </div>
            <div className="spacer" />
            {view === 'storage' && (
              <div className="search">
                <span style={{ opacity: 0.5 }}>⌕</span>
                <input placeholder="Поиск по имени и тегам…" value={query} onChange={(e) => setQuery(e.target.value)} />
              </div>
            )}
          </div>

          <div className="scroll" ref={scrollRef}>
            {view === 'home'     && <Dashboard files={files} folders={folders} reload={reload} reloadFolders={reloadFolders} goto={setView} />}
            {view === 'storage'  && <Storage files={files} folders={folders} groups={groups} query={query} reload={reload} reloadFolders={reloadFolders} />}
            {view === 'analysis' && <Analysis files={files} folders={folders} models={models} reload={reload} />}
            {view === 'models'   && <Models results={null} />}
          </div>
        </main>
      </div>
    </>
  );
}
