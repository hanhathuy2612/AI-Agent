import { CommonModule } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  OnDestroy,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';

import { JobStreamService } from './core/services/job-stream.service';
import { JobsApiService } from './core/services/jobs-api.service';
import { AgentEvent } from './models/agent-event.model';
import { JobStatus } from './models/job-status.model';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './app.html',
  styleUrl: './app.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class App implements OnInit, OnDestroy {
  private readonly jobsApi = inject(JobsApiService);
  private readonly stream = inject(JobStreamService);

  readonly userRequest = signal('Build a Spring Boot REST API for User entity');
  readonly currentJobId = signal<string | null>(null);
  readonly currentStatus = signal<JobStatus | null>(null);
  readonly events = signal<AgentEvent[]>([]);
  readonly criticOutput = signal('');

  readonly isSubmitting = signal(false);
  readonly errorMessage = signal<string | null>(null);

  readonly hasEvents = computed(() => this.events().length > 0);

  private eventsSub?: Subscription;

  ngOnInit(): void {
    this.eventsSub = this.stream.events$.subscribe((event: AgentEvent) => {
      this.events.update((events) => [...events, event]);

      if (event.step === 'critic' && event.phase === 'log') {
        this.criticOutput.update((text) => text + event.message);
      }
    });
  }

  runJob(): void {
    const trimmedRequest = this.userRequest().trim();
    if (!trimmedRequest) {
      return;
    }

    this.isSubmitting.set(true);
    this.errorMessage.set(null);
    this.events.set([]);
    this.criticOutput.set('');
    this.currentJobId.set(null);
    this.currentStatus.set(null);

    this.jobsApi.createJob(trimmedRequest).subscribe({
      next: (res) => {
        this.currentJobId.set(res.job_id);
        this.stream.connect(res.job_id);
        this.isSubmitting.set(false);
      },
      error: (err) => {
        console.error(err);
        this.errorMessage.set('Failed to create job. Please check backend is running.');
        this.isSubmitting.set(false);
      },
    });
  }

  ngOnDestroy(): void {
    this.eventsSub?.unsubscribe();
    this.stream.disconnect();
  }
}
