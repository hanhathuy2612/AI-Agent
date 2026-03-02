import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

import { JobStatus } from '../../models/job-status.model';

export interface CreateJobResponse {
  job_id: string;
}

@Injectable({
  providedIn: 'root',
})
export class JobsApiService {
  private readonly baseUrl = 'http://localhost:8000';

  constructor(private readonly http: HttpClient) {}

  createJob(userRequest: string): Observable<CreateJobResponse> {
    return this.http.post<CreateJobResponse>(`${this.baseUrl}/api/jobs`, {
      user_request: userRequest,
    });
  }

  getJob(jobId: string): Observable<JobStatus> {
    return this.http.get<JobStatus>(`${this.baseUrl}/api/jobs/${jobId}`);
  }
}

