import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

import {
  KidsContentPlanResponse,
  KidsPlanRequest,
  KidsPlanSaveRequest,
  KidsPlanSaveResponse,
  KidsPostDraftRequest,
  KidsPostDraftResponse,
  KidsPostTemplatesRequest,
  KidsPostTemplatesResponse,
  SavedPlanDetailResponse,
  SavedPlanListResponse,
} from '../../models/kids-plan.models';

@Injectable({
  providedIn: 'root',
})
export class KidsPlanService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = 'http://localhost:8000';

  planKids(request: KidsPlanRequest): Observable<KidsContentPlanResponse> {
    return this.http.post<KidsContentPlanResponse>(`${this.baseUrl}/api/kids/plan`, request);
  }

  savePlanToServer(request: KidsPlanSaveRequest): Observable<KidsPlanSaveResponse> {
    return this.http.post<KidsPlanSaveResponse>(`${this.baseUrl}/api/kids/plan/save`, request);
  }

  getSavedPlansList(): Observable<SavedPlanListResponse> {
    return this.http.get<SavedPlanListResponse>(`${this.baseUrl}/api/kids/plan/saved`);
  }

  getSavedPlan(id: string): Observable<SavedPlanDetailResponse> {
    return this.http.get<SavedPlanDetailResponse>(`${this.baseUrl}/api/kids/plan/saved/${id}`);
  }

  getPostTemplates(
    request: KidsPostTemplatesRequest
  ): Observable<KidsPostTemplatesResponse> {
    return this.http.post<KidsPostTemplatesResponse>(
      `${this.baseUrl}/api/kids/post/templates`,
      request
    );
  }

  writePostDrafts(request: KidsPostDraftRequest): Observable<KidsPostDraftResponse> {
    return this.http.post<KidsPostDraftResponse>(
      `${this.baseUrl}/api/kids/post/draft`,
      request
    );
  }
}
