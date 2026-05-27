import React, { useState, useEffect, useCallback } from 'react';
import { Pair, Verdict } from '../types';
import { submitVerdict, getPreviewUrl } from '../api';
import ImageCompare from './ImageCompare';
import GroupIndicator from './GroupIndicator';

interface Props {
  initialPair: Pair;
  onComplete: () => void;
}

export default function ABTestStage({ initialPair, onComplete }: Props) {
  const [currentPair, setCurrentPair] = useState<Pair>(initialPair);
  const [isZooming, setIsZooming] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [flashSide, setFlashSide] = useState<'left' | 'right' | 'both' | null>(null);
  const [groupFiles, setGroupFiles] = useState<any[]>([]);

  // Fetch group files for indicator
  useEffect(() => {
    fetch(`/api/groups`)
      .then((r) => r.json())
      .then((groups) => {
        const group = groups.find((g: any) => g.id === currentPair.group_id);
        if (group) setGroupFiles(group.files);
      })
      .catch(console.error);
  }, [currentPair.group_id]);

  const handleVerdict = useCallback(
    async (verdict: Verdict) => {
      if (isProcessing) return;
      setIsProcessing(true);

      // Visual flash feedback
      if (verdict === 'keep_left') setFlashSide('right');
      else if (verdict === 'keep_right') setFlashSide('left');
      else if (verdict === 'eliminate_both') setFlashSide('both');

      try {
        const result = await submitVerdict(verdict);

        if (result.done) {
          setTimeout(() => onComplete(), 300);
        } else if (result.next_pair) {
          setTimeout(() => {
            setCurrentPair(result.next_pair!);
            setFlashSide(null);
          }, 200);
        }
      } catch (e) {
        console.error('Verdict error:', e);
      } finally {
        setIsProcessing(false);
      }
    },
    [isProcessing, onComplete]
  );

  // Keyboard handler
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (isProcessing) return;

      switch (e.key) {
        case 'ArrowLeft':
          e.preventDefault();
          handleVerdict('keep_left');
          break;
        case 'ArrowRight':
          e.preventDefault();
          handleVerdict('keep_right');
          break;
        case 'ArrowUp':
          e.preventDefault();
          handleVerdict('keep_both');
          break;
        case 'ArrowDown':
          e.preventDefault();
          handleVerdict('eliminate_both');
          break;
        case ' ':
          e.preventDefault();
          setIsZooming(true);
          break;
      }
    };

    const handleKeyUp = (e: KeyboardEvent) => {
      if (e.key === ' ') {
        e.preventDefault();
        setIsZooming(false);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('keyup', handleKeyUp);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('keyup', handleKeyUp);
    };
  }, [handleVerdict, isProcessing]);

  return (
    <div className="abtest-stage">
      {/* Top progress bar */}
      <div className="abtest-top-bar">
        <div className="abtest-progress-info">
          <span>相似组</span>
          <span className="abtest-progress-num">
            {currentPair.group_index} / {currentPair.total_groups}
          </span>
        </div>
        <div className="abtest-progress-bar">
          <div
            className="abtest-progress-fill"
            style={{
              width: `${(currentPair.group_index / currentPair.total_groups) * 100}%`,
            }}
          />
        </div>
      </div>

      {/* Image comparison area */}
      <div className={`abtest-compare-area ${flashSide ? `flash-${flashSide}` : ''}`}>
        <ImageCompare
          leftPath={currentPair.left.path}
          rightPath={currentPair.right.path}
          leftFilename={currentPair.left.filename}
          rightFilename={currentPair.right.filename}
          isZooming={isZooming}
        />
      </div>

      {/* Bottom indicator and controls */}
      <div className="abtest-bottom">
        <GroupIndicator
          files={groupFiles}
          currentLeft={currentPair.left}
          currentRight={currentPair.right}
        />

        <div className="abtest-shortcuts">
          <span className="shortcut">
            <kbd>←</kbd> 保留左图
          </span>
          <span className="shortcut">
            <kbd>→</kbd> 保留右图
          </span>
          <span className="shortcut">
            <kbd>↑</kbd> 双保
          </span>
          <span className="shortcut">
            <kbd>↓</kbd> 双杀
          </span>
          <span className="shortcut">
            <kbd>Space</kbd> 放大
          </span>
        </div>
      </div>
    </div>
  );
}
