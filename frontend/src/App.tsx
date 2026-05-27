import React, { useState, useCallback } from 'react';
import { ScanProgress, Pair, ViewMode } from './types';
import { startScan, getCurrentPair } from './api';
import { useScanWebSocket } from './hooks/useScanWebSocket';
import FolderSelector from './components/FolderSelector';
import ScanProgressView from './components/ScanProgress';
import ABTestStage from './components/ABTestStage';
import Results from './components/Results';

const defaultProgress: ScanProgress = {
  status: 'idle',
  percent: 0,
  total_files: 0,
  processed: 0,
  current_file: '',
  blurry_count: 0,
  bad_exposure_count: 0,
  similar_groups: 0,
  raw_count: 0,
  message: '',
};

export default function App() {
  const [view, setView] = useState<ViewMode>('folder');
  const [progress, setProgress] = useState<ScanProgress>(defaultProgress);
  const [currentPair, setCurrentPair] = useState<Pair | null>(null);

  const handleProgress = useCallback((p: ScanProgress) => {
    setProgress(p);
  }, []);

  const { connected } = useScanWebSocket(handleProgress, view === 'scanning' || view === 'abtest');

  const handleFolderSelect = async (folder: string) => {
    try {
      const result = await startScan(folder);
      if (result.error) {
        alert(result.error);
        return;
      }
      setView('scanning');
    } catch (e) {
      alert('启动扫描失败: ' + e);
    }
  };

  const handleScanReady = useCallback(async () => {
    try {
      const pairData = await getCurrentPair();
      if (pairData.done) {
        setView('results');
      } else {
        setCurrentPair({
          left: pairData.left!,
          right: pairData.right!,
          group_id: pairData.group_id!,
          group_index: pairData.group_index!,
          total_groups: pairData.total_groups!,
        });
        setView('abtest');
      }
    } catch (e) {
      console.error('Failed to get pair:', e);
    }
  }, []);

  const handleComplete = useCallback(() => {
    setView('results');
  }, []);

  const handleRestart = useCallback(() => {
    setView('folder');
    setProgress(defaultProgress);
    setCurrentPair(null);
  }, []);

  return (
    <div className="app">
      {view === 'folder' && <FolderSelector onSelect={handleFolderSelect} />}

      {view === 'scanning' && (
        <ScanProgressView progress={progress} onReady={handleScanReady} />
      )}

      {view === 'abtest' && currentPair && (
        <ABTestStage initialPair={currentPair} onComplete={handleComplete} />
      )}

      {view === 'results' && <Results onRestart={handleRestart} />}

      <style>{appStyles}</style>
    </div>
  );
}

const appStyles = `
  .app {
    width: 100vw;
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: #0d1117;
  }

  /* ── FolderSelector ─────────────────────────────── */
  .folder-selector {
    max-width: 720px;
    margin: 0 auto;
    padding: 48px 24px;
    width: 100%;
    display: flex;
    flex-direction: column;
    height: 100vh;
  }
  .folder-header {
    text-align: center;
    margin-bottom: 32px;
  }
  .folder-header h1 {
    font-size: 36px;
    font-weight: 700;
    color: #58a6ff;
    letter-spacing: 2px;
  }
  .folder-header .subtitle {
    color: #8b949e;
    font-size: 14px;
    margin-top: 4px;
  }
  .folder-content {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 16px;
    min-height: 0;
  }
  .path-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 12px;
    background: #161b22;
    border-radius: 8px;
    border: 1px solid #30363d;
  }
  .btn-icon {
    padding: 6px 12px;
    background: #21262d;
    color: #c9d1d9;
    border-radius: 6px;
    font-size: 13px;
    transition: background 0.15s;
  }
  .btn-icon:hover:not(:disabled) { background: #30363d; }
  .btn-icon:disabled { opacity: 0.4; cursor: not-allowed; }
  .current-path {
    flex: 1;
    font-size: 14px;
    color: #8b949e;
    font-family: monospace;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .folder-list {
    flex: 1;
    overflow-y: auto;
    border: 1px solid #30363d;
    border-radius: 8px;
    background: #161b22;
  }
  .folder-item {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 16px;
    cursor: pointer;
    transition: background 0.15s;
    border-bottom: 1px solid #21262d;
  }
  .folder-item:last-child { border-bottom: none; }
  .folder-item:hover { background: #21262d; }
  .folder-icon { font-size: 18px; }
  .folder-name { font-size: 14px; color: #c9d1d9; }
  .folder-empty, .folder-loading {
    padding: 32px;
    text-align: center;
    color: #484f58;
    font-size: 14px;
  }
  .folder-actions {
    text-align: center;
  }
  .btn-primary {
    padding: 12px 32px;
    background: #238636;
    color: white;
    border-radius: 8px;
    font-size: 16px;
    font-weight: 600;
    transition: background 0.15s;
  }
  .btn-primary:hover { background: #2ea043; }
  .btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
  .btn-secondary {
    padding: 8px 16px;
    background: #30363d;
    color: #c9d1d9;
    border-radius: 6px;
    font-size: 14px;
    transition: background 0.15s;
  }
  .btn-secondary:hover { background: #484f58; }
  .manual-path {
    padding-top: 8px;
    font-size: 13px;
    color: #8b949e;
  }
  .manual-input-row {
    display: flex;
    gap: 8px;
    margin-top: 8px;
  }
  .manual-input-row input {
    flex: 1;
    padding: 8px 12px;
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    color: #c9d1d9;
    font-size: 14px;
    font-family: monospace;
    outline: none;
  }
  .manual-input-row input:focus { border-color: #58a6ff; }

  /* ── ScanProgress ───────────────────────────────── */
  .scan-progress {
    max-width: 640px;
    margin: 0 auto;
    padding: 48px 24px;
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 24px;
  }
  .progress-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }
  .progress-header h2 { font-size: 20px; font-weight: 600; }
  .percent {
    font-size: 28px;
    font-weight: 700;
    color: #58a6ff;
    font-variant-numeric: tabular-nums;
  }
  .progress-bar-container {
    height: 8px;
    background: #21262d;
    border-radius: 4px;
    overflow: hidden;
  }
  .progress-bar {
    height: 100%;
    background: linear-gradient(90deg, #238636, #58a6ff);
    border-radius: 4px;
    transition: width 0.3s ease;
  }
  .stats-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
  }
  .stat-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 16px;
    text-align: center;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .stat-value {
    font-size: 24px;
    font-weight: 700;
    color: #e6edf3;
    font-variant-numeric: tabular-nums;
  }
  .stat-label {
    font-size: 12px;
    color: #8b949e;
  }
  .log-area {
    flex: 1;
    min-height: 120px;
    max-height: 240px;
    overflow-y: auto;
    background: #0d1117;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 12px;
    font-family: monospace;
    font-size: 12px;
  }
  .log-line {
    color: #484f58;
    line-height: 1.6;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .log-line:first-child { color: #8b949e; }
  .error-message {
    padding: 16px;
    background: #3d1114;
    border: 1px solid #f85149;
    border-radius: 8px;
    color: #f85149;
    font-size: 14px;
  }

  /* ── ABTestStage ────────────────────────────────── */
  .abtest-stage {
    width: 100%;
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .abtest-top-bar {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 8px 16px;
    background: #161b22;
    border-bottom: 1px solid #21262d;
    flex-shrink: 0;
  }
  .abtest-progress-info {
    font-size: 13px;
    color: #8b949e;
    white-space: nowrap;
    display: flex;
    gap: 6px;
    align-items: center;
  }
  .abtest-progress-num {
    color: #58a6ff;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .abtest-progress-bar {
    flex: 1;
    height: 3px;
    background: #21262d;
    border-radius: 2px;
    overflow: hidden;
  }
  .abtest-progress-fill {
    height: 100%;
    background: #58a6ff;
    transition: width 0.3s ease;
  }
  .abtest-compare-area {
    flex: 1;
    min-height: 0;
    position: relative;
    transition: opacity 0.2s;
  }
  .abtest-compare-area.flash-left {
    animation: flashLeft 0.25s ease;
  }
  .abtest-compare-area.flash-right {
    animation: flashRight 0.25s ease;
  }
  .abtest-compare-area.flash-both {
    animation: flashBoth 0.25s ease;
  }
  @keyframes flashLeft {
    0% { opacity: 1; }
    50% { opacity: 0.4; clip-path: inset(0 50% 0 0); }
    100% { opacity: 1; }
  }
  @keyframes flashRight {
    0% { opacity: 1; }
    50% { opacity: 0.4; clip-path: inset(0 0 0 50%); }
    100% { opacity: 1; }
  }
  @keyframes flashBoth {
    0% { opacity: 1; }
    50% { opacity: 0.3; }
    100% { opacity: 1; }
  }
  .abtest-bottom {
    padding: 12px 16px;
    background: #161b22;
    border-top: 1px solid #21262d;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .abtest-shortcuts {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
    justify-content: center;
  }
  .shortcut {
    font-size: 12px;
    color: #484f58;
    display: flex;
    align-items: center;
    gap: 4px;
  }
  kbd {
    display: inline-block;
    padding: 2px 6px;
    background: #21262d;
    border: 1px solid #30363d;
    border-radius: 4px;
    font-size: 11px;
    font-family: monospace;
    color: #8b949e;
  }

  /* ── ImageCompare ───────────────────────────────── */
  .image-compare {
    width: 100%;
    height: 100%;
    display: flex;
    position: relative;
    cursor: default;
  }
  .image-compare:active { cursor: grab; }
  .compare-side {
    flex: 1;
    display: flex;
    flex-direction: column;
    position: relative;
    overflow: hidden;
  }
  .compare-image {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #0d1117;
    min-height: 0;
    overflow: hidden;
  }
  .compare-image img {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
  }
  .compare-image.zoomed {
    cursor: crosshair;
  }
  .compare-image.zoomed img {
    display: none;
  }
  .compare-label {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    background: #161b22;
    font-size: 12px;
  }
  .label-key {
    color: #58a6ff;
    font-weight: 600;
    white-space: nowrap;
  }
  .label-name {
    color: #8b949e;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .compare-divider {
    width: 2px;
    background: #30363d;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    flex-shrink: 0;
  }
  .divider-line {
    flex: 1;
    width: 1px;
    background: #30363d;
  }
  .divider-badge {
    background: #30363d;
    color: #8b949e;
    padding: 4px 8px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: 700;
  }

  /* ── GroupIndicator ─────────────────────────────── */
  .group-indicator {
    display: flex;
    gap: 6px;
    justify-content: center;
    align-items: center;
  }
  .indicator-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #30363d;
    transition: all 0.2s;
  }
  .indicator-dot.current {
    background: #58a6ff;
    box-shadow: 0 0 6px rgba(88,166,255,0.5);
    transform: scale(1.3);
  }
  .indicator-dot.eliminated {
    background: #21262d;
    opacity: 0.4;
  }

  /* ── Results ────────────────────────────────────── */
  .results-page {
    max-width: 800px;
    margin: 0 auto;
    padding: 32px 24px;
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 24px;
    height: 100vh;
    overflow-y: auto;
  }
  .results-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .results-header h2 { font-size: 24px; font-weight: 700; }
  .results-stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
  }
  .result-stat {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 16px;
    text-align: center;
  }
  .result-stat.alive { border-color: #238636; }
  .result-stat.eliminated { border-color: #da3633; }
  .result-stat-value {
    display: block;
    font-size: 28px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }
  .result-stat.alive .result-stat-value { color: #3fb950; }
  .result-stat.eliminated .result-stat-value { color: #f85149; }
  .result-stat-label {
    display: block;
    font-size: 12px;
    color: #8b949e;
    margin-top: 4px;
  }
  .trash-stats {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 16px;
  }
  .trash-stats h3 { font-size: 14px; color: #8b949e; margin-bottom: 8px; }
  .trash-categories { display: flex; flex-direction: column; gap: 4px; }
  .trash-cat {
    display: flex;
    justify-content: space-between;
    font-size: 13px;
    padding: 4px 0;
  }
  .trash-cat-name { color: #c9d1d9; font-family: monospace; }
  .trash-cat-count { color: #8b949e; }
  .results-tabs {
    display: flex;
    gap: 4px;
    border-bottom: 1px solid #30363d;
    padding-bottom: 0;
  }
  .tab-btn {
    padding: 8px 16px;
    background: transparent;
    color: #8b949e;
    font-size: 13px;
    border-bottom: 2px solid transparent;
    transition: all 0.15s;
  }
  .tab-btn:hover { color: #c9d1d9; }
  .tab-btn.active {
    color: #58a6ff;
    border-bottom-color: #58a6ff;
  }
  .results-tab-content { flex: 1; min-height: 0; }
  .summary-content {
    padding: 16px 0;
    line-height: 1.8;
    font-size: 14px;
    color: #c9d1d9;
  }
  .summary-content strong { color: #e6edf3; }
  .summary-content code {
    background: #21262d;
    padding: 2px 6px;
    border-radius: 4px;
    font-size: 13px;
  }
  .trash-hint {
    margin-top: 12px;
    color: #8b949e;
    font-size: 13px;
  }
  .file-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 8px;
    padding: 16px 0;
  }
  .file-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }
  .file-card img {
    width: 100%;
    height: 80px;
    object-fit: cover;
  }
  .file-card-name {
    padding: 4px 8px;
    font-size: 11px;
    color: #8b949e;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .file-card.eliminated { opacity: 0.6; }
  .file-card-reason {
    padding: 2px 8px 6px;
    font-size: 10px;
    color: #f85149;
  }
  .results-loading {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100vh;
    gap: 12px;
    color: #8b949e;
  }
  .spinner {
    width: 32px;
    height: 32px;
    border: 3px solid #30363d;
    border-top-color: #58a6ff;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }
  @keyframes spin {
    to { transform: rotate(360deg); }
  }
`;
