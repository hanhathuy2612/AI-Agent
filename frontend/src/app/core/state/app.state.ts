import { Injectable, signal } from '@angular/core';

export type ActiveTab = 'kids-content-planner' | 'adult-content-planner' | 'kids-plan-history';

@Injectable({
  providedIn: 'root',
})
export class AppState {
  readonly activeTab = signal<ActiveTab>('kids-content-planner');

  /** When set, KidsPlanComponent will restore this plan and then clear it. */
  readonly restorePlanId = signal<string | null>(null);

  setActiveTab(tab: ActiveTab): void {
    this.activeTab.set(tab);
  }

  getActiveTab(): ActiveTab {
    return this.activeTab();
  }

  /** Switch to kids planner and restore the given saved plan id. */
  restorePlanAndGoToKids(planId: string): void {
    this.restorePlanId.set(planId);
    this.activeTab.set('kids-content-planner');
  }

  clearRestorePlanId(): void {
    this.restorePlanId.set(null);
  }
}
