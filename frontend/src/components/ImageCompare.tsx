import React, { useState, useRef, useCallback, useEffect } from 'react';
import { getPreviewUrl } from '../api';

interface Props {
  leftPath: string;
  rightPath: string;
  leftFilename: string;
  rightFilename: string;
  isZooming: boolean;
}

export default function ImageCompare({
  leftPath,
  rightPath,
  leftFilename,
  rightFilename,
  isZooming,
}: Props) {
  const [zoomPos, setZoomPos] = useState({ x: 50, y: 50 });
  const containerRef = useRef<HTMLDivElement>(null);
  const isDragging = useRef(false);

  const handleMouseMove = useCallback(
    (e: React.MouseEvent) => {
      if (!isZooming || !containerRef.current) return;

      const rect = containerRef.current.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * 100;
      const y = ((e.clientY - rect.top) / rect.height) * 100;
      setZoomPos({ x: Math.max(0, Math.min(100, x)), y: Math.max(0, Math.min(100, y)) });
    },
    [isZooming]
  );

  const handleMouseDown = useCallback(() => {
    if (isZooming) isDragging.current = true;
  }, [isZooming]);

  const handleMouseUp = useCallback(() => {
    isDragging.current = false;
  }, []);

  // Reset zoom position when zoom mode toggles
  useEffect(() => {
    if (isZooming) {
      setZoomPos({ x: 50, y: 50 });
    }
  }, [isZooming]);

  const zoomScale = 2; // 200%
  const bgStyle = (path: string) => {
    if (!isZooming) return {};
    return {
      backgroundImage: `url(${getPreviewUrl(path, 'large')})`,
      backgroundSize: `${zoomScale * 100}%`,
      backgroundPosition: `${zoomPos.x}% ${zoomPos.y}%`,
      backgroundRepeat: 'no-repeat' as const,
    };
  };

  return (
    <div
      className="image-compare"
      ref={containerRef}
      onMouseMove={handleMouseMove}
      onMouseDown={handleMouseDown}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseUp}
    >
      <div className="compare-side left-side">
        <div
          className={`compare-image ${isZooming ? 'zoomed' : ''}`}
          style={bgStyle(leftPath)}
        >
          {!isZooming && (
            <img
              src={getPreviewUrl(leftPath)}
              alt="Left"
              draggable={false}
            />
          )}
        </div>
        <div className="compare-label">
          <span className="label-key">← 保留</span>
          <span className="label-name">{leftFilename}</span>
        </div>
      </div>

      <div className="compare-divider">
        <div className="divider-line" />
        <span className="divider-badge">VS</span>
        <div className="divider-line" />
      </div>

      <div className="compare-side right-side">
        <div
          className={`compare-image ${isZooming ? 'zoomed' : ''}`}
          style={bgStyle(rightPath)}
        >
          {!isZooming && (
            <img
              src={getPreviewUrl(rightPath)}
              alt="Right"
              draggable={false}
            />
          )}
        </div>
        <div className="compare-label">
          <span className="label-key">保留 →</span>
          <span className="label-name">{rightFilename}</span>
        </div>
      </div>
    </div>
  );
}
