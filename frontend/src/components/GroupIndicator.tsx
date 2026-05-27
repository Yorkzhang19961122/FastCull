import React from 'react';
import { FileInfo } from '../types';

interface Props {
  files: FileInfo[];
  currentLeft: FileInfo | null;
  currentRight: FileInfo | null;
}

export default function GroupIndicator({ files, currentLeft, currentRight }: Props) {
  return (
    <div className="group-indicator">
      {files.map((file, i) => {
        const isCurrent =
          file.path === currentLeft?.path || file.path === currentRight?.path;
        const isEliminated = file.status === 'eliminated';

        return (
          <div
            key={file.path}
            className={`indicator-dot ${isCurrent ? 'current' : ''} ${
              isEliminated ? 'eliminated' : ''
            }`}
            title={file.filename}
          />
        );
      })}
    </div>
  );
}
