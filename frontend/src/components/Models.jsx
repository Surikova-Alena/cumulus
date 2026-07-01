import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

const CLS_LINEUP = [
  { key: 'resnet50',        name: 'ResNet50',        fam: 'Residual CNN',   desc: 'Классическая остаточная сеть. Глубокая и точная — опорная точка сравнения.' },
  { key: 'efficientnet_b0', name: 'EfficientNet-B0', fam: 'Scaled CNN',     desc: 'Сбалансированное масштабирование. Хорошая точность при малом размере.' },
  { key: 'mobilenetv3',     name: 'MobileNetV3',     fam: 'Mobile CNN',     desc: 'Лёгкая сеть для слабого железа. Быстрый инференс, компактные веса.' },
  { key: 'vit_tiny',        name: 'ViT-Tiny',        fam: 'Transformer',    desc: 'Vision Transformer: внимание вместо свёрток. Иной архитектурный подход.' },
  { key: 'convnext_tiny',   name: 'ConvNeXt-Tiny',   fam: 'Modern CNN',     desc: 'Свёртки, переосмысленные под идеи трансформеров. Сильный современный бейзлайн.' },
];

const DET_LINEUP = [
  { key: 'yolov8n', name: 'YOLOv8n', fam: 'One-stage', desc: 'Быстрый одностадийный детектор. Реальное время, компактный.' },
  { key: 'rtdetr',  name: 'RT-DETR', fam: 'Transformer', desc: 'Детектор-трансформер. Самый точный, но медленнее.' },
  { key: 'ssd',     name: 'SSD',     fam: 'Classic one-stage', desc: 'Классический одностадийный детектор. Проще и слабее современных.' },
];

const pct = (x) => (x == null ? '—' : (x * 100).toFixed(1) + '%');

function Section({ title, lineup, data, metricCols }) {
  const results = data?.results || {};
  const available = data?.available || [];
  const best = data?.best || null;
  const rows = Object.entries(results).sort((a, b) => (b[1][metricCols.sortKey] ?? 0) - (a[1][metricCols.sortKey] ?? 0));
  const trained = rows.length > 0;

  return (
    <>
      <div className="model-grid">
        {lineup.map((m) => (
          <div key={m.key} className="model-card glass">
            <div className="fam">{m.fam}</div>
            <div className="mname">{m.name}{best === m.key ? ' ★' : ''}</div>
            <div className="desc">{m.desc}</div>
            {results[m.key]
              ? <span className="badge done">{metricCols.badge(results[m.key])}</span>
              : <span className="badge">{available.length ? 'нет инференса' : 'ожидает обучения'}</span>}
          </div>
        ))}
      </div>

      <div className="panel glass">
        <h3>{title}{best ? ` — лучшая: ${best}` : ''}</h3>
        {!trained
          ? <div className="empty">Метрики появятся после загрузки весов.</div>
          : <table className="mtable">
              <thead><tr>
                <th>Модель</th>
                {metricCols.cols.map((c) => <th key={c.key}>{c.label}</th>)}
              </tr></thead>
              <tbody>
                {rows.map(([k, v]) => (
                  <tr key={k} style={k === best ? { background: 'var(--grad-soft)' } : null}>
                    <td className="mn">{k}{k === best ? ' ★' : ''}</td>
                    {metricCols.cols.map((c) => <td key={c.key}>{c.fmt(v[c.key])}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>}
      </div>
    </>
  );
}

export default function Models() {
  const [cls, setCls] = useState(null);
  const [det, setDet] = useState(null);
  useEffect(() => {
    api.trainedResults().then(setCls).catch(() => setCls({ results: {} }));
    api.detResults().then(setDet).catch(() => setDet({ results: {} }));
  }, []);

  const clsCols = {
    sortKey: 'f1',
    badge: (v) => `F1 ${pct(v.f1)} · ${v.size_mb} MB`,
    cols: [
      { key: 'accuracy', label: 'Accuracy', fmt: pct },
      { key: 'precision', label: 'Precision', fmt: pct },
      { key: 'recall', label: 'Recall', fmt: pct },
      { key: 'f1', label: 'F1', fmt: pct },
      { key: 'inference_ms', label: 'Время', fmt: (x) => `${x} ms` },
      { key: 'size_mb', label: 'Размер', fmt: (x) => `${x} MB` },
    ],
  };
  const detCols = {
    sortKey: 'map',
    badge: (v) => `mAP ${pct(v.map)} · ${v.size_mb} MB`,
    cols: [
      { key: 'map', label: 'mAP@50-95', fmt: pct },
      { key: 'map50', label: 'mAP@50', fmt: pct },
      { key: 'precision', label: 'Precision', fmt: pct },
      { key: 'recall', label: 'Recall', fmt: pct },
      { key: 'inference_ms', label: 'Время', fmt: (x) => `${x} ms` },
      { key: 'size_mb', label: 'Размер', fmt: (x) => `${x} MB` },
    ],
  };

  return (
    <div className="fade">
      <div className="block-label">Классификация сцены · 5 архитектур</div>
      <Section title="Сравнение архитектур (классификация)" lineup={CLS_LINEUP} data={cls} metricCols={clsCols} />

      <div className="block-label" style={{ marginTop: 26 }}>Детекция объектов · 3 модели · 19 классов</div>
      <Section title="Сравнение детекторов" lineup={DET_LINEUP} data={det} metricCols={detCols} />
    </div>
  );
}
