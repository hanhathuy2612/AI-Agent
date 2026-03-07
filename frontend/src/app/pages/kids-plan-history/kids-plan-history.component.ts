import {
  ChangeDetectionStrategy,
  Component,
  inject,
  signal,
} from '@angular/core';

import { KidsPlanService } from '../../core/services/kids-plan.service';
import { AppState } from '../../core/state/app.state';
import { SavedPlanItem } from '../../models/kids-plan.models';

@Component({
  selector: 'app-kids-plan-history',
  standalone: true,
  templateUrl: './kids-plan-history.component.html',
  styleUrl: './kids-plan-history.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class KidsPlanHistoryComponent {
  private readonly api = inject(KidsPlanService);
  private readonly appState = inject(AppState);

  readonly items = signal<SavedPlanItem[]>([]);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);

  constructor() {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set(null);
    this.api.getSavedPlansList().subscribe({
      next: (res) => {
        this.items.set(res.items);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(err?.error?.detail ?? err?.message ?? 'Không tải được danh sách');
        this.loading.set(false);
      },
    });
  }

  goToPlanner(): void {
    this.appState.setActiveTab('kids-content-planner');
  }

  restore(planId: string): void {
    this.appState.restorePlanAndGoToKids(planId);
  }

  formatDate(iso: string | null | undefined): string {
    if (!iso) return '—';
    const d = new Date(iso);
    return d.toLocaleString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  }
}
