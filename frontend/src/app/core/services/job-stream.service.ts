import { Injectable, OnDestroy } from '@angular/core';
import { Observable, Subject } from 'rxjs';
import { AgentEvent } from '../../models/agent-event.model';

@Injectable({
  providedIn: 'root',
})
export class JobStreamService implements OnDestroy {
  #socket: WebSocket | null = null;
  #currentJobId: string | null = null;
  #reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  #manualClose = false;

  #eventsSubject = new Subject<AgentEvent>();
  readonly events$: Observable<AgentEvent> = this.#eventsSubject.asObservable();

  #connectionSubject = new Subject<'open' | 'closed' | 'error'>();
  readonly connection$: Observable<'open' | 'closed' | 'error'> =
    this.#connectionSubject.asObservable();

  connect(jobId: string): void {
    this.disconnect();
    this.#manualClose = false;
    this.#currentJobId = jobId;
    this.#open(jobId);
  }

  disconnect(): void {
    this.#manualClose = true;
    this.#currentJobId = null;
    this.#clearReconnect();
    if (this.#socket) {
      this.#socket.close();
      this.#socket = null;
    }
  }

  ngOnDestroy(): void {
    this.disconnect();
    this.#eventsSubject.complete();
    this.#connectionSubject.complete();
  }

  #open(jobId: string): void {
    const url = `ws://localhost:8000/ws/jobs/${jobId}`;
    console.log(`[WS] Connecting to ${url}`);
    this.#socket = new WebSocket(url);

    this.#socket.onopen = () => {
      console.log('[WS] Connected');
      this.#connectionSubject.next('open');
    };

    this.#socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as AgentEvent;
        this.#eventsSubject.next(data);
      } catch (e) {
        console.error('[WS] Failed to parse event', e);
      }
    };

    this.#socket.onerror = (err) => {
      console.error('[WS] Error', err);
      this.#connectionSubject.next('error');
    };

    this.#socket.onclose = (ev) => {
      console.warn(`[WS] Closed (code=${ev.code}, reason=${ev.reason})`);
      this.#connectionSubject.next('closed');
      this.#socket = null;

      if (!this.#manualClose && this.#currentJobId) {
        this.#scheduleReconnect(this.#currentJobId);
      }
    };
  }

  #scheduleReconnect(jobId: string): void {
    this.#clearReconnect();
    console.log('[WS] Reconnecting in 2s...');
    this.#reconnectTimer = setTimeout(() => {
      if (this.#currentJobId === jobId && !this.#manualClose) {
        this.#open(jobId);
      }
    }, 2000);
  }

  #clearReconnect(): void {
    if (this.#reconnectTimer) {
      clearTimeout(this.#reconnectTimer);
      this.#reconnectTimer = null;
    }
  }
}
