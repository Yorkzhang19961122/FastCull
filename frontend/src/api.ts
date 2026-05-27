import { ScanProgress, PairResponse, VerdictResponse, FolderResponse, ResultsResponse, Verdict } from './types';

const BASE = '';

export async function startScan(folder: string): Promise<{ status: string; folder: string; error?: string }> {
  const res = await fetch(`${BASE}/api/scan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ folder }),
  });
  return res.json();
}

export async function getStatus(): Promise<ScanProgress> {
  const res = await fetch(`${BASE}/api/status`);
  return res.json();
}

export async function getCurrentPair(): Promise<PairResponse> {
  const res = await fetch(`${BASE}/api/pair/current`);
  return res.json();
}

export async function submitVerdict(verdict: Verdict): Promise<VerdictResponse> {
  const res = await fetch(`${BASE}/api/pair/verdict`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ verdict }),
  });
  return res.json();
}

export async function getResults(): Promise<ResultsResponse> {
  const res = await fetch(`${BASE}/api/results`);
  return res.json();
}

export async function listFolders(path?: string): Promise<FolderResponse> {
  const params = path ? `?path=${encodeURIComponent(path)}` : '';
  const res = await fetch(`${BASE}/api/folders${params}`);
  return res.json();
}

export function getPreviewUrl(path: string, size: string = 'large'): string {
  return `${BASE}/api/preview?path=${encodeURIComponent(path)}&size=${size}`;
}
