import axios from 'axios';
import type { JobStatusResponse, ScoutResult, JobListItem } from '../types';

const api = axios.create({
  baseURL: '/api',
});

export async function startScout(
  ticker: string,
  includeResearch: boolean = true
): Promise<{ job_id: string; status: string; ticker: string }> {
  const res = await api.post('/scout', null, {
    params: { ticker, include_research: includeResearch },
  });
  return res.data;
}

export async function getJobStatus(jobId: string): Promise<JobStatusResponse> {
  const res = await api.get(`/status/${jobId}`);
  return res.data;
}

export async function getJobResult(jobId: string): Promise<ScoutResult> {
  const res = await api.get(`/result/${jobId}`);
  return res.data;
}

export async function listJobs(): Promise<JobListItem[]> {
  const res = await api.get('/jobs');
  return res.data;
}

export async function healthCheck(): Promise<{ status: string }> {
  const res = await api.get('/health');
  return res.data;
}
