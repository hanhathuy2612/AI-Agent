export type AgentStep = 'planner' | 'code' | 'review' | 'critic' | 'job';
export type AgentPhase = 'started' | 'finished' | 'log' | 'error';

export interface AgentEvent {
  job_id: string;
  step: AgentStep;
  phase: AgentPhase;
  message: string;
  timestamp: string;
  payload?: Record<string, unknown> | null;
}

