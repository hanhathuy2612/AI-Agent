export type JobStatusValue = 'pending' | 'running' | 'done' | 'error';

export interface JobStatus {
  id: string;
  status: JobStatusValue;
  result?: string | null;
  error?: string | null;
  created_at: string;
  updated_at: string;
}
