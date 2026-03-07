import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { KidsPlanComponent } from './pages/kids-plan/kids-plan.component';
import { KidsPlanHistoryComponent } from './pages/kids-plan-history/kids-plan-history.component';
import { AppState } from './core/state/app.state';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule, KidsPlanComponent, KidsPlanHistoryComponent],
  templateUrl: './app.html',
  styleUrl: './app.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class App {
  protected readonly appState = inject(AppState);

  onKidsContentPlanner(): void {
    this.appState.setActiveTab('kids-content-planner');
  }

  onPlanHistory(): void {
    this.appState.setActiveTab('kids-plan-history');
  }

  onAdultContentPlanner(): void {
    this.appState.setActiveTab('adult-content-planner');
  }
}
