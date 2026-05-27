export interface ScanProgress {
  status: 'idle' | 'scanning' | 'processing' | 'grouping' | 'ready' | 'error';
  percent: number;
  total_files: number;
  processed: number;
  current_file: string;
  blurry_count: number;
  bad_exposure_count: number;
  similar_groups: number;
  raw_count: number;
  message: string;
}

export interface FileInfo {
  path: string;
  filename: string;
  format: string;
  size: number;
  timestamp: number;
  is_blurry: boolean;
  is_bad_exposure: boolean;
  blur_score: number;
  status: 'alive' | 'eliminated';
  group_id: number;
}

export interface Pair {
  left: FileInfo;
  right: FileInfo;
  group_id: number;
  group_index: number;
  total_groups: number;
}

export interface PairResponse {
  done: boolean;
  left?: FileInfo;
  right?: FileInfo;
  group_id?: number;
  group_index?: number;
  total_groups?: number;
  message?: string;
}

export interface VerdictResponse {
  done: boolean;
  status: ScanProgress;
  next_pair?: {
    left: FileInfo;
    right: FileInfo;
    group_id: number;
    group_index: number;
    total_groups: number;
  };
  error?: string;
}

export interface FolderItem {
  name: string;
  path: string;
  is_dir: boolean;
}

export interface FolderResponse {
  current: string;
  parent: string | null;
  items: FolderItem[];
  error?: string;
}

export interface ResultsResponse {
  total: number;
  alive: number;
  eliminated: number;
  blurry: number;
  bad_exposure: number;
  similar_groups: number;
  raw_count: number;
  trash_stats: Record<string, number>;
  alive_files: FileInfo[];
  eliminated_files: FileInfo[];
}

export type ViewMode = 'folder' | 'scanning' | 'abtest' | 'results';
export type Verdict = 'keep_left' | 'keep_right' | 'keep_both' | 'eliminate_both';
