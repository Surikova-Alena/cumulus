import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

const TASK_LABELS = {
  classification: 'Классификация',
  detection: 'Детектирование',
  segmentation: 'Сегментация',
  tracking: 'Трекинг',
};

const TASK_INFO = {
  classification: { d: 'Определяет, к какому классу относится изображение целиком (одна метка на фото).', m: 'Фото' },
  detection: { d: 'Находит объекты на изображении и обводит их рамками с подписью класса.', m: 'Фото' },
  segmentation: { d: 'Выделяет объекты попиксельно — точная маска формы, а не просто рамка.', m: 'Фото' },
  tracking: { d: 'Отслеживает объекты в видео, сохраняя их ID между кадрами.', m: 'Видео' },
};

const MODEL_INFO = {
  resnet50: { d: 'Глубокая остаточная CNN. Высокая точность, но тяжелее остальных.', m: 'Фото' },
  efficientnet_b0: { d: 'CNN со сбалансированным масштабированием. Точность при малом размере.', m: 'Фото' },
  mobilenetv3: { d: 'Лёгкая мобильная CNN. Самая быстрая и компактная, для слабого железа.', m: 'Фото' },
  vit_tiny: { d: 'Vision Transformer: внимание вместо свёрток. Иной архитектурный подход.', m: 'Фото' },
  convnext_tiny: { d: 'Свёртки в духе трансформеров. Сильный современный бейзлайн.', m: 'Фото' },
  yolov8n: { d: 'Быстрый одностадийный детектор. Работает в реальном времени.', m: 'Фото' },
  rtdetr: { d: 'Детектор-трансформер. Самый точный, без постобработки (NMS).', m: 'Фото' },
  ssd: { d: 'Классический одностадийный детектор. Проще и слабее современных.', m: 'Фото' },
  'yolov8n-seg': { d: 'YOLO с масками — детекция и сегментация объектов сразу.', m: 'Фото' },
  sam: { d: 'Segment Anything — выделяет любой объект без обучения под класс.', m: 'Фото' },
  bytetrack: { d: 'Трекер по совпадению рамок (IoU). Быстрый и простой.', m: 'Видео' },
  deepsort: { d: 'Трекер с признаками внешности — устойчивее при перекрытиях.', m: 'Видео' },
};

const TRAINED_MODELS = {
  classification: ['resnet50', 'efficientnet_b0', 'mobilenetv3', 'vit_tiny', 'convnext_tiny'],
  detection: ['yolov8n', 'rtdetr', 'ssd'],
};

function Chip({ on, onClick, label, tip }) {
  return (
    <span className="tip">
      <button className={`chip ${on ? 'on' : ''}`} onClick={onClick}>{label}</button>
      {tip && (
        <span className="tipbox">
          {tip.d}
          <span className="media">Обрабатывает: {tip.m}</span>
        </span>
      )}
    </span>
  );
}

export default function Analysis({ files, folders, models, reload }) {
  const [fileId, setFileId] = useState(null);
  const [task, setTask] = useState('classification');
  const [selModels, setSelModels] = useState([]);
  const [running, setRunning] = useState(false);
  const [res, setRes] = useState(null);
  const [folderFilter, setFolderFilter] = useState('all');
  const [imgDim, setImgDim] = useState(null);

  const isTrained = !!TRAINED_MODELS[task];
  const taskModels = isTrained ? TRAINED_MODELS[task] : (models[task] || []);
  const visibleFiles = folderFilter === 'all' ? files : files.filter((f) => f.folder === folderFilter);
  const selFile = files.find((f) => f.id === fileId);

  useEffect(() => { setSelModels([]); setRes(null); }, [task]);
  const toggleModel = (m) => setSelModels((s) => (s.includes(m) ? s.filter((x) => x !== m) : [...s, m]));

  const run = async () => {
    if (!fileId || selModels.length === 0) return;
    setRunning(true); setRes(null); setImgDim(null);
    try {
      if (isTrained) {
        const metrics = [];
        let boxes = null;
        for (const mk of selModels) {
          try {
            const r = task === 'classification'
              ? await api.classifyTrained(fileId, mk)
              : await api.detectTrained(fileId, mk);
            if (task === 'classification') {
              metrics.push({ model: mk, inference_ms: r.inference_ms, result: { predictions: r.result.predictions } });
            } else {
              metrics.push({ model: mk, inference_ms: r.inference_ms, result: { detections: r.result.detections, count: r.result.total } });
              if (!boxes && r.result.detections.length) boxes = { model: mk, dets: r.result.detections };
            }
          } catch (e) {
            metrics.push({ model: mk, inference_ms: 0, result: {}, error: String(e) });
          }
        }
        setRes({ task, metrics, boxes });
      } else {
        const r = await api.runCV({ file_id: fileId, task, models: selModels, save_tags: true });
        setRes(r);
      }
      reload();
    } catch (e) {
      setRes({ error: String(e) });
    } finally {
      setRunning(false);
    }
  };

  const maxMs = res?.metrics?.length ? Math.max(...res.metrics.map((m) => m.inference_ms || 0), 1) : 1;

  return (
    <div className="analysis fade">
      <div className="panel glass">
        <h3>Настройка</h3>

        <div className="field">
          <label>Выбор папки</label>
          <div className="chips">
            <button className={`chip ${folderFilter === 'all' ? 'on' : ''}`} onClick={() => setFolderFilter('all')}>Все</button>
            {folders.map((fo) => (
              <button key={fo.id} className={`chip ${folderFilter === fo.name ? 'on' : ''}`} onClick={() => setFolderFilter(fo.name)}>
                {fo.name} <span className="cnt">{files.filter((f) => f.folder === fo.name).length}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="field">
          <label>Прикрепить фотографию(-и)</label>
          <div className="chips">
            {visibleFiles.length === 0 && <span style={{ color: 'var(--ink-3)', fontSize: 13 }}>Нет файлов в этой папке</span>}
            {visibleFiles.map((f) => (
              <button key={f.id} className={`chip ${fileId === f.id ? 'on' : ''}`} onClick={() => { setFileId(f.id); setRes(null); }}>
                {f.type === 'video' ? '🎬 ' : '🖼 '}{f.name.slice(0, 16)}
              </button>
            ))}
          </div>
          {selFile && (
            <div className="cv-prev fade">
              {selFile.type === 'image' ? <img src={api.rawUrl(selFile.id)} alt={selFile.name} />
                : selFile.type === 'video' ? <video controls src={api.rawUrl(selFile.id)} />
                : <div className="ph-big">📄</div>}
              <div className="nm">{selFile.name}</div>
            </div>
          )}
        </div>

        <div className="field">
          <label>Выбор задачи</label>
          <div className="chips">
            {Object.keys(TASK_LABELS).map((t) => (
              <Chip key={t} on={task === t} onClick={() => setTask(t)} label={TASK_LABELS[t]} tip={TASK_INFO[t]} />
            ))}
          </div>
        </div>

        <div className="field">
          <label>Выбор архитектуры (можно несколько)</label>
          <div className="chips">
            {taskModels.map((m) => (
              <Chip key={m} on={selModels.includes(m)} onClick={() => toggleModel(m)} label={m} tip={MODEL_INFO[m]} />
            ))}
          </div>
        </div>

        <button className="run" disabled={!fileId || selModels.length === 0 || running} onClick={run}>
          {running ? <span className="spin" /> : 'Запустить анализ'}
        </button>
      </div>

      <div className="panel glass">
        <h3>Результат</h3>
        {!res && !running && <div className="empty">Прикрепите фотографию, выберите задачу и архитектуру.</div>}
        {running && <div className="empty"><span className="spin" /><br /><br />Обработка…</div>}
        {res?.error && <div className="empty" style={{ color: 'var(--a-pink)' }}>{res.error}</div>}
        {res && !res.error && (
          <div className="fade">
            {}
            {task === 'detection' && res.boxes && selFile && (
              <div className="det-wrap">
                <img src={api.rawUrl(selFile.id)} alt="результат"
                     onLoad={(e) => setImgDim({ w: e.target.naturalWidth, h: e.target.naturalHeight })} />
                {imgDim && (
                  <svg className="det-overlay" viewBox={`0 0 ${imgDim.w} ${imgDim.h}`} preserveAspectRatio="xMidYMid meet">
                    {res.boxes.dets.map((d, i) => {
                      const [x1, y1, x2, y2] = d.box;
                      const fs = Math.max(imgDim.w, imgDim.h) * 0.022;
                      return (
                        <g key={i}>
                          <rect x={x1} y={y1} width={x2 - x1} height={y2 - y1}
                                className="det-box" />
                          <rect x={x1} y={y1 - fs * 1.4} width={(d.label.length + 5) * fs * 0.6} height={fs * 1.4}
                                className="det-tagbg" />
                          <text x={x1 + fs * 0.3} y={y1 - fs * 0.4} className="det-tag" style={{ fontSize: fs }}>
                            {d.label} {(d.confidence * 100).toFixed(0)}%
                          </text>
                        </g>
                      );
                    })}
                  </svg>
                )}
                <div className="det-note">рамки: {res.boxes.model} · объектов: {res.boxes.dets.length}</div>
              </div>
            )}

            {}
            {!(task === 'detection' && res.boxes) && !res.output_url && selFile && selFile.type === 'image' && (
              <img className="result-media" src={api.rawUrl(selFile.id)} alt={selFile.name} />
            )}

            {}
            {res.output_url && (res.task === 'tracking'
              ? <video className="result-media" controls src={api.outputUrl(res.output_url)} />
              : <img className="result-media" src={api.outputUrl(res.output_url)} alt="результат" />)}

            <table className="mtable">
              <thead><tr><th>Архитектура</th><th>Время</th><th style={{ width: '40%' }}>Скорость</th></tr></thead>
              <tbody>
                {res.metrics.map((m) => (
                  <tr key={m.model}>
                    <td className="mn">{m.model}</td>
                    <td>{m.error ? '—' : `${m.inference_ms} ms`}</td>
                    <td>{m.error ? <span style={{ color: 'var(--a-pink)', fontSize: 12 }}>ошибка</span>
                      : <div className="bar" style={{ width: `${100 - (m.inference_ms / maxMs) * 70}%` }} />}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="breakdown">
              {res.metrics.map((m) => (
                <div key={m.model}>
                  <b>{m.model}</b>{' — '}
                  {m.error ? 'не удалось'
                    : m.result.predictions ? m.result.predictions.slice(0, 3).map((p) => `${p.label} (${(p.confidence * 100).toFixed(0)}%)`).join(', ')
                    : m.result.detections ? `объектов: ${m.result.count}`
                    : m.result.instances != null ? `сегментов: ${m.result.instances}`
                    : m.result.unique_objects != null ? `уникальных: ${m.result.unique_objects}, кадров: ${m.result.frames}`
                    : ''}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
