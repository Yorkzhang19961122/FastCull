import React, { useEffect, useState } from 'react';
import { ResultsResponse, FileInfo } from '../types';
import { getResults, getPreviewUrl } from '../api';

interface Props {
  onRestart: () => void;
}

export default function Results({ onRestart }: Props) {
  const [results, setResults] = useState<ResultsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<'summary' | 'alive' | 'eliminated'>('summary');

  useEffect(() => {
    getResults()
      .then((data) => {
        setResults(data);
        setLoading(false);
      })
      .catch(console.error);
  }, []);

  if (loading || !results) {
    return (
      <div className="results-loading">
        <div className="spinner" />
        <span>加载结果中...</span>
      </div>
    );
  }

  const formatSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  };

  return (
    <div className="results-page">
      <div className="results-header">
        <h2>选片结果</h2>
        <button className="btn-primary" onClick={onRestart}>
          重新开始
        </button>
      </div>

      <div className="results-stats">
        <div className="result-stat">
          <span className="result-stat-value">{results.total}</span>
          <span className="result-stat-label">总文件数</span>
        </div>
        <div className="result-stat alive">
          <span className="result-stat-value">{results.alive}</span>
          <span className="result-stat-label">保留</span>
        </div>
        <div className="result-stat eliminated">
          <span className="result-stat-value">{results.eliminated}</span>
          <span className="result-stat-label">淘汰</span>
        </div>
        <div className="result-stat">
          <span className="result-stat-value">{results.blurry}</span>
          <span className="result-stat-label">模糊</span>
        </div>
        <div className="result-stat">
          <span className="result-stat-value">{results.bad_exposure}</span>
          <span className="result-stat-label">曝光异常</span>
        </div>
        <div className="result-stat">
          <span className="result-stat-value">{results.similar_groups}</span>
          <span className="result-stat-label">相似组</span>
        </div>
      </div>

      {results.trash_stats && Object.values(results.trash_stats).some((v) => v > 0) && (
        <div className="trash-stats">
          <h3>垃圾桶分类</h3>
          <div className="trash-categories">
            {Object.entries(results.trash_stats).map(([cat, count]) => (
              <div key={cat} className="trash-cat">
                <span className="trash-cat-name">{cat}</span>
                <span className="trash-cat-count">{count} 个文件</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="results-tabs">
        <button
          className={`tab-btn ${tab === 'summary' ? 'active' : ''}`}
          onClick={() => setTab('summary')}
        >
          汇总
        </button>
        <button
          className={`tab-btn ${tab === 'alive' ? 'active' : ''}`}
          onClick={() => setTab('alive')}
        >
          保留文件 ({results.alive})
        </button>
        <button
          className={`tab-btn ${tab === 'eliminated' ? 'active' : ''}`}
          onClick={() => setTab('eliminated')}
        >
          淘汰文件 ({results.eliminated})
        </button>
      </div>

      <div className="results-tab-content">
        {tab === 'summary' && (
          <div className="summary-content">
            <p>
              共扫描 <strong>{results.total}</strong> 个文件，
              保留 <strong>{results.alive}</strong> 个，
              淘汰 <strong>{results.eliminated}</strong> 个。
            </p>
            <p>
              其中模糊照片 <strong>{results.blurry}</strong> 张，
              曝光异常 <strong>{results.bad_exposure}</strong> 张，
              相似组 <strong>{results.similar_groups}</strong> 个。
            </p>
            <p>
              RAW 文件共 <strong>{results.raw_count}</strong> 个。
            </p>
            <p className="trash-hint">
              淘汰的文件已移入隐藏目录 <code>.trash/</code>，按原因分为三个子目录。
              如需恢复，可直接从该目录取回。
            </p>
          </div>
        )}

        {tab === 'alive' && (
          <div className="file-grid">
            {results.alive_files.map((f) => (
              <div key={f.path} className="file-card">
                <img src={getPreviewUrl(f.path, 'thumb')} alt={f.filename} />
                <span className="file-card-name">{f.filename}</span>
              </div>
            ))}
          </div>
        )}

        {tab === 'eliminated' && (
          <div className="file-grid">
            {results.eliminated_files.map((f) => (
              <div key={f.path} className="file-card eliminated">
                <img src={getPreviewUrl(f.path, 'thumb')} alt={f.filename} />
                <span className="file-card-name">{f.filename}</span>
                <span className="file-card-reason">
                  {f.is_blurry ? '模糊' : f.is_bad_exposure ? '曝光异常' : '手动淘汰'}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
