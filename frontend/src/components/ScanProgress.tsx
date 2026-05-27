import React, { useEffect, useState } from 'react';
import { ScanProgress } from '../types';

interface Props {
  progress: ScanProgress;
  onReady: () => void;
}

export default function ScanProgressView({ progress, onReady }: Props) {
  const [logs, setLogs] = useState<string[]>([]);

  useEffect(() => {
    if (progress.current_file) {
      setLogs((prev) => {
        const newLog = `[${progress.processed}/${progress.total_files}] ${progress.current_file}`;
        const updated = [newLog, ...prev];
        return updated.slice(0, 50); // 保留最近 50 条
      });
    }
  }, [progress.current_file, progress.processed, progress.total_files]);

  useEffect(() => {
    if (progress.status === 'ready') {
      onReady();
    }
  }, [progress.status, onReady]);

  const statusText: Record<string, string> = {
    scanning: '扫描文件中...',
    processing: '处理图像中...',
    grouping: '聚类分组中...',
    ready: '扫描完成',
    error: '发生错误',
  };

  return (
    <div className="scan-progress">
      <div className="progress-header">
        <h2>{statusText[progress.status] || progress.status}</h2>
        <span className="percent">{progress.percent}%</span>
      </div>

      <div className="progress-bar-container">
        <div
          className="progress-bar"
          style={{ width: `${progress.percent}%` }}
        />
      </div>

      <div className="stats-row">
        <div className="stat-card">
          <span className="stat-value">{progress.blurry_count}</span>
          <span className="stat-label">模糊照片</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{progress.similar_groups}</span>
          <span className="stat-label">相似组</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{progress.raw_count}</span>
          <span className="stat-label">RAW 文件</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{progress.bad_exposure_count}</span>
          <span className="stat-label">曝光异常</span>
        </div>
      </div>

      <div className="log-area">
        {logs.map((log, i) => (
          <div key={i} className="log-line">
            {log}
          </div>
        ))}
      </div>

      {progress.status === 'error' && (
        <div className="error-message">{progress.message}</div>
      )}
    </div>
  );
}
