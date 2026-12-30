import { useEffect, useState } from 'react';

import type { EvidenceItem } from './lib/format.mjs';

/** Các kiểu dưới đây khớp với `incident_viewer/models.py`. */
export interface Suspect {
  service: string;
  score: number | null;
  mechanism: string | null;
}

export interface IncidentRow {
  run_id: string;
  analysis_id: string;
  incident_id: string;
  estimated_start_time: string | null;
  detected_at: string;
  resolved_at: string | null;
  symptom_service: string | null;
  symptom_ties: string[];
  verdict: string;
  top1: Suspect | null;
  quality_status: string | null;
}

export type ScorePart = 'A' | 'T' | 'P' | 'E' | 'V';

export interface RankedService extends Suspect {
  rank: number;
  component: string | null;
  components: Partial<Record<ScorePart, number | null>> | null;
  propagation_path: string[];
  missing_modalities: string[];
}

export interface IncidentDetail extends Omit<IncidentRow, 'top1'> {
  duration_s: number | null;
  symptom: {
    service: string | null;
    signal: string | null;
    entity: string | null;
    first_seen: string | null;
  } | null;
  verdict_reason: string | null;
  top1: RankedService | null;
  ranking: RankedService[];
  weights: Partial<Record<ScorePart, number>> | null;
  quality_reasons: string[] | null;
  top1_by_method: Record<string, string | null>;
  unavailable_modalities: string[];
  analysis_finished_at: string | null;
  result_sha256: string;
  integrity: 'ok' | 'mismatch' | 'unverified';
  evaluation: {
    status: 'scored' | 'not_scored';
    root_cause_service: string | null;
    top1_correct: boolean | null;
  } | null;
}

export interface AnalysisRow {
  run_id: string;
  analysis_id: string;
  finished_at: string | null;
  quality_status: string | null;
  quality_reasons: string[] | null;
  unavailable_modalities: string[];
  incident_ids: string[];
}

export interface Health {
  status: 'ok' | 'degraded';
  analyses: number;
  incidents: number;
  skipped: number;
  not_completed: number;
}

export interface Graph {
  window_start: string;
  window_end: string;
  nodes: { id: string; kind: 'service' | 'infrastructure' }[];
  edges: {
    source: string;
    target: string;
    type: string;
    calls: number | null;
    errors: number | null;
  }[];
}

export interface TimelineCell {
  state: 'normal' | 'abnormal' | 'silent' | 'no_data';
  ratio: number | null;
  signal: string | null;
  entity: string | null;
}

export interface Timeline {
  windows: { start: string; end: string; used: boolean }[];
  rows: { service: string; cells: TimelineCell[] }[];
}

/** Bằng chứng kèm service đang bị xét (`candidate`); `service` là nơi quan sát được. */
export type Evidence = EvidenceItem & { candidate: string; rank: number };

export type Loaded<T> =
  { state: 'loading' } | { state: 'error'; message: string } | { state: 'ready'; data: T };

/** Khóa của một sự cố: cùng một mã sự cố có thể có ở nhiều lần phân tích nên phải đủ ba phần. */
export const keyOf = (row: Pick<IncidentRow, 'run_id' | 'analysis_id' | 'incident_id'>) =>
  [row.run_id, row.analysis_id, row.incident_id] as const;

export const incidentPath = (key: readonly string[]) =>
  `/api/v1/incidents/${key.map(encodeURIComponent).join('/')}`;

async function getJson<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { message?: string } | null;
    throw new Error(body?.message ?? `Máy chủ trả mã ${response.status}`);
  }
  return (await response.json()) as T;
}

/** Tải nhiều địa chỉ cùng lúc; đổi trang giữa chừng thì hủy lần tải cũ. */
export function useApi<T extends unknown[]>(...paths: { [K in keyof T]: string }): Loaded<T> {
  const key = paths.join('\n');
  const [loaded, setLoaded] = useState<{ key: string; result: Loaded<T> } | null>(null);

  useEffect(() => {
    const abort = new AbortController();
    Promise.all(key.split('\n').map((path) => getJson<unknown>(path, abort.signal))).then(
      (data) => setLoaded({ key, result: { state: 'ready', data: data as T } }),
      (error: unknown) => {
        if (abort.signal.aborted) return;
        console.error(error);
        const offline = error instanceof TypeError;
        const message = offline
          ? 'Không kết nối được máy chủ. Kiểm tra lệnh python -m incident_viewer còn chạy không.'
          : (error as Error).message;
        setLoaded({ key, result: { state: 'error', message } });
      },
    );
    return () => abort.abort();
  }, [key]);

  return loaded?.key === key ? loaded.result : { state: 'loading' };
}
