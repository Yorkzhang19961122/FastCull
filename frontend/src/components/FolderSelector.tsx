import React, { useState, useEffect, useCallback } from 'react';
import { FolderItem, FolderResponse } from '../types';
import { listFolders } from '../api';

interface Props {
  onSelect: (folder: string) => void;
}

export default function FolderSelector({ onSelect }: Props) {
  const [currentPath, setCurrentPath] = useState('');
  const [parentPath, setParentPath] = useState<string | null>(null);
  const [items, setItems] = useState<FolderItem[]>([]);
  const [manualPath, setManualPath] = useState('');
  const [loading, setLoading] = useState(false);

  const loadFolders = useCallback(async (path?: string) => {
    setLoading(true);
    try {
      const data = await listFolders(path);
      if (data.error) {
        console.error(data.error);
        return;
      }
      setCurrentPath(data.current);
      setParentPath(data.parent);
      setItems(data.items);
    } catch (e) {
      console.error('Failed to load folders:', e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFolders();
  }, [loadFolders]);

  const handleNavigate = (path: string) => {
    loadFolders(path);
  };

  const handleManualSubmit = () => {
    if (manualPath.trim()) {
      onSelect(manualPath.trim());
    }
  };

  return (
    <div className="folder-selector">
      <div className="folder-header">
        <h1>FastCull</h1>
        <p className="subtitle">极速选片助手 v1.0</p>
      </div>

      <div className="folder-content">
        <div className="path-bar">
          <button
            className="btn-icon"
            onClick={() => parentPath && handleNavigate(parentPath)}
            disabled={!parentPath}
          >
            ↑ 上级目录
          </button>
          <span className="current-path">{currentPath}</span>
        </div>

        {loading ? (
          <div className="folder-loading">加载中...</div>
        ) : (
          <div className="folder-list">
            {items.map((item) => (
              <div
                key={item.path}
                className="folder-item"
                onClick={() => handleNavigate(item.path)}
              >
                <span className="folder-icon">📁</span>
                <span className="folder-name">{item.name}</span>
              </div>
            ))}
            {items.length === 0 && (
              <div className="folder-empty">无子目录</div>
            )}
          </div>
        )}

        <div className="folder-actions">
          <button
            className="btn-primary"
            onClick={() => onSelect(currentPath)}
            disabled={!currentPath}
          >
            扫描当前目录
          </button>
        </div>

        <div className="manual-path">
          <span>或直接输入路径：</span>
          <div className="manual-input-row">
            <input
              type="text"
              placeholder="/path/to/photos"
              value={manualPath}
              onChange={(e) => setManualPath(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleManualSubmit()}
            />
            <button className="btn-secondary" onClick={handleManualSubmit}>
              确认
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
