import {
  ChangeDetectionStrategy,
  Component,
  computed,
  DestroyRef,
  effect,
  inject,
  signal,
} from '@angular/core';
import { form, FormField, min, required, submit } from '@angular/forms/signals';

import { FormFieldComponent } from '../../shared/components/form-field/form-field.component';
import { KidsPlanService } from '../../core/services/kids-plan.service';
import { AppState } from '../../core/state/app.state';
import {
  KidsBrandStage,
  KidsCalendarDayEntry,
  KidsCalendarOption,
  KidsCompetitionLevel,
  KidsContentPlanResponse,
  KidsMainGoal,
  KidsPlanRequest,
  KidsPricingLevel,
  KidsSubNiche,
  KidsTone,
  PostDraft,
  PostTemplateOption,
  SavedPlanItem,
} from '../../models/kids-plan.models';

const LOADING_STEPS = [
  'Đang phân tích thông tin trung tâm…',
  'Đang xây dựng chiến lược nội dung…',
  'Đang thiết kế lịch 30 ngày…',
  'Đang hoàn thiện kế hoạch…',
];

// Map partial lowercase keywords → color token
const CONTENT_TYPE_COLORS: [string, string][] = [
  ['giáo dục', 'blue'],
  ['giao duc', 'blue'],
  ['kiến thức', 'blue'],
  ['social', 'purple'],
  ['proof', 'purple'],
  ['ưu đãi', 'orange'],
  ['khuyến', 'orange'],
  ['promotion', 'orange'],
  ['story', 'green'],
  ['câu chuyện', 'green'],
  ['behind', 'teal'],
  ['hậu trường', 'teal'],
  ['q&a', 'pink'],
  ['hỏi đáp', 'pink'],
];

export function resolveContentTypeColor(type: string): string {
  const lower = type.toLowerCase();
  for (const [key, color] of CONTENT_TYPE_COLORS) {
    if (lower.includes(key)) return color;
  }
  return 'default';
}

/** Form model for Kids plan (camelCase, all fields required for signal form; usp empty string when none). */
interface KidsPlanFormModel {
  location: string;
  subNiche: KidsSubNiche;
  competitionLevel: KidsCompetitionLevel;
  mainGoal: KidsMainGoal;
  currentClasses: number;
  avgStudentsPerClass: number;
  usp: string;
  pricingLevel: KidsPricingLevel;
  brandStage: KidsBrandStage;
  tone: KidsTone;
}

const INITIAL_KIDS_PLAN_MODEL: KidsPlanFormModel = {
  location: 'Hồ Chí Minh',
  subNiche: 'primary',
  competitionLevel: 'medium',
  mainGoal: 'new_enrollments',
  currentClasses: 1,
  avgStudentsPerClass: 10,
  usp: '',
  pricingLevel: 'medium',
  brandStage: 'growing',
  tone: 'parent_focus',
};

const SAVED_PLAN_KEY = 'kids_plan_saved';

interface SavedPlanPayload {
  plan: KidsContentPlanResponse;
  profile: KidsPlanRequest;
  savedAt: string;
}

@Component({
  selector: 'app-kids-plan',
  standalone: true,
  imports: [FormField, FormFieldComponent],
  templateUrl: './kids-plan.component.html',
  styleUrl: './kids-plan.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class KidsPlanComponent {
  private readonly api = inject(KidsPlanService);
  private readonly appState = inject(AppState);

  /** Signal form model – single source of truth for form values. */
  readonly kidsPlanModel = signal<KidsPlanFormModel>({ ...INITIAL_KIDS_PLAN_MODEL });

  /** Signal form with validation (location required; current classes & average students per class >= 1). */
  readonly kidsForm = form(this.kidsPlanModel, (s) => {
    required(s.location, { message: 'Vui lòng nhập địa điểm trung tâm.' });
    min(s.currentClasses, 1, { message: 'Số lớp phải từ 1 trở lên.' });
    min(s.avgStudentsPerClass, 1, { message: 'Sĩ số phải từ 1 trở lên.' });
  });

  readonly isLoading = signal(false);
  readonly loadingStep = signal('');
  readonly errorMessage = signal<string | null>(null);
  readonly plan = signal<KidsContentPlanResponse | null>(null);

  readonly expandedStrategyId = signal<string | null>(null);
  readonly contentTypeFilter = signal<string>('');

  readonly calendars = computed<KidsCalendarOption[]>(() => this.plan()?.calendars ?? []);
  readonly selectedCalendarId = signal<string | null>(null);

  readonly selectedCalendar = computed<KidsCalendarOption | null>(() => {
    const cals = this.calendars();
    if (!cals.length) return null;
    const id = this.selectedCalendarId();
    return cals.find((c) => c.id === id) ?? cals[0];
  });

  readonly availableContentTypes = computed<string[]>(() => {
    const cal = this.selectedCalendar();
    if (!cal) return [];
    return [...new Set(cal.days.map((d) => d.content_type))].sort();
  });

  readonly filteredDays = computed(() => {
    const cal = this.selectedCalendar();
    if (!cal) return [];
    const filter = this.contentTypeFilter();
    if (!filter) return cal.days;
    return cal.days.filter((d) => d.content_type === filter);
  });

  // Modal state for Khung bài / Viết bài
  readonly modalOpen = signal(false);
  readonly modalMode = signal<'templates' | 'drafts' | null>(null);
  readonly modalDayEntry = signal<KidsCalendarDayEntry | null>(null);
  readonly modalTemplates = signal<PostTemplateOption[] | null>(null);
  readonly modalDrafts = signal<PostDraft[] | null>(null);
  readonly modalLoading = signal(false);
  readonly modalError = signal<string | null>(null);

  /** Timestamp of last save to browser (ISO string); null if none. */
  readonly savedAt = signal<string | null>(null);

  /** Plans saved on server (PostgreSQL). */
  readonly savedPlansFromServer = signal<SavedPlanItem[]>([]);
  readonly saveToServerError = signal<string | null>(null);
  readonly saveToServerSuccess = signal<string | null>(null);
  readonly loadingSavedList = signal(false);

  private loadingInterval: ReturnType<typeof setInterval> | null = null;

  constructor() {
    inject(DestroyRef).onDestroy(() => this.stopLoadingAnimation());
    this.savedAt.set(this.getSavedPlanTimestamp());
    this.loadSavedPlansList();

    // When user clicks "Khôi phục" from Plan History, restore that plan
    effect(() => {
      const id = this.appState.restorePlanId();
      if (id) {
        this.appState.clearRestorePlanId();
        this.restorePlanFromServer(id);
      }
    });
  }

  contentTypeColor(type: string): string {
    return resolveContentTypeColor(type);
  }

  toggleStrategy(id: string): void {
    this.expandedStrategyId.update((cur) => (cur === id ? null : id));
  }

  setContentTypeFilter(value: string): void {
    this.contentTypeFilter.set(value);
  }

  selectCalendar(id: string): void {
    this.selectedCalendarId.set(id);
    this.contentTypeFilter.set('');
  }

  /** Build API profile from current form model. */
  private getProfileRequest(): KidsPlanRequest {
    const m = this.kidsPlanModel();
    return {
      location: m.location,
      sub_niche: m.subNiche,
      competition_level: m.competitionLevel,
      main_goal: m.mainGoal,
      current_classes: m.currentClasses,
      avg_students_per_class: m.avgStudentsPerClass,
      usp: m.usp.trim() || null,
      pricing_level: m.pricingLevel,
      brand_stage: m.brandStage,
      tone: m.tone,
    };
  }

  openTemplates(dayEntry: KidsCalendarDayEntry): void {
    this.modalDayEntry.set(dayEntry);
    this.modalMode.set('templates');
    this.modalOpen.set(true);
    this.modalError.set(null);
    this.modalTemplates.set(null);
    this.modalLoading.set(true);

    this.api
      .getPostTemplates({
        profile: this.getProfileRequest(),
        day_entry: dayEntry,
        num_versions: 3,
      })
      .subscribe({
        next: (res) => {
          this.modalTemplates.set(res.post_templates);
          this.modalLoading.set(false);
        },
        error: (err) => {
          this.modalError.set(err?.error?.detail ?? err?.message ?? 'Lỗi không xác định');
          this.modalLoading.set(false);
        },
      });
  }

  openDrafts(dayEntry: KidsCalendarDayEntry, template?: PostTemplateOption | null): void {
    this.modalDayEntry.set(dayEntry);
    this.modalMode.set('drafts');
    this.modalOpen.set(true);
    this.modalError.set(null);
    this.modalDrafts.set(null);
    this.modalLoading.set(true);

    this.api
      .writePostDrafts({
        profile: this.getProfileRequest(),
        day_entry: dayEntry,
        template: template ?? null,
        num_versions: 2,
      })
      .subscribe({
        next: (res) => {
          this.modalDrafts.set(res.drafts);
          this.modalLoading.set(false);
        },
        error: (err) => {
          this.modalError.set(err?.error?.detail ?? err?.message ?? 'Lỗi không xác định');
          this.modalLoading.set(false);
        },
      });
  }

  closeModal(): void {
    this.modalOpen.set(false);
    this.modalMode.set(null);
    this.modalDayEntry.set(null);
    this.modalTemplates.set(null);
    this.modalDrafts.set(null);
    this.modalError.set(null);
  }

  /** Read saved-at timestamp from localStorage if any. */
  private getSavedPlanTimestamp(): string | null {
    try {
      const raw = localStorage.getItem(SAVED_PLAN_KEY);
      if (!raw) return null;
      const data = JSON.parse(raw) as SavedPlanPayload;
      return data.savedAt ?? null;
    } catch {
      return null;
    }
  }

  /** Save current plan + profile to localStorage. */
  savePlanToBrowser(): void {
    const p = this.plan();
    if (!p) return;
    const payload: SavedPlanPayload = {
      plan: p,
      profile: this.getProfileRequest(),
      savedAt: new Date().toISOString(),
    };
    try {
      localStorage.setItem(SAVED_PLAN_KEY, JSON.stringify(payload));
      this.savedAt.set(payload.savedAt);
    } catch (e) {
      console.warn('Could not save plan to browser', e);
    }
  }

  /** Download current plan as JSON file. */
  downloadPlanJson(): void {
    const p = this.plan();
    if (!p) return;
    const blob = new Blob([JSON.stringify(p, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `kids-plan-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  /** Download selected calendar as CSV (client-side from current plan). */
  downloadCalendarCsv(): void {
    const cal = this.selectedCalendar();
    if (!cal) return;
    const rows: string[][] = [
      ['Ngày', 'Loại bài', 'Pillar', 'Mục tiêu', 'Gợi ý nội dung'],
      ...cal.days.map((d) => [String(d.day), d.content_type, d.pillar, d.objective, d.idea]),
    ];
    const csv = rows
      .map((row) => row.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(','))
      .join('\n');
    const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `kids-calendar-${cal.id}-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  /** Restore plan (and optionally form) from localStorage. */
  restorePlanFromBrowser(): void {
    try {
      const raw = localStorage.getItem(SAVED_PLAN_KEY);
      if (!raw) return;
      const data = JSON.parse(raw) as SavedPlanPayload;
      this.plan.set(data.plan);
      this.selectedCalendarId.set(data.plan.calendars[0]?.id ?? null);
      this.expandedStrategyId.set(null);
      this.contentTypeFilter.set('');
      const pr = data.profile;
      this.kidsPlanModel.set({
        location: pr.location,
        subNiche: pr.sub_niche,
        competitionLevel: pr.competition_level,
        mainGoal: pr.main_goal,
        currentClasses: pr.current_classes,
        avgStudentsPerClass: pr.avg_students_per_class,
        usp: pr.usp ?? '',
        pricingLevel: pr.pricing_level,
        brandStage: pr.brand_stage,
        tone: pr.tone,
      });
    } catch (e) {
      console.warn('Could not restore plan from browser', e);
    }
  }

  /** Format saved-at for display (e.g. "14:30 03/07/2025"). */
  formatSavedAt(iso: string | null): string {
    if (!iso) return '';
    const d = new Date(iso);
    return d.toLocaleString('vi-VN', {
      hour: '2-digit',
      minute: '2-digit',
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    });
  }

  /** Save current plan to server (PostgreSQL). */
  savePlanToServer(): void {
    const p = this.plan();
    if (!p) return;
    this.saveToServerError.set(null);
    this.saveToServerSuccess.set(null);
    this.api
      .savePlanToServer({
        plan: p,
        profile: this.getProfileRequest(),
      })
      .subscribe({
        next: (res) => {
          this.saveToServerSuccess.set(`Đã lưu (${this.formatSavedAt(res.saved_at)})`);
          this.loadSavedPlansList();
        },
        error: (err) => {
          this.saveToServerError.set(err?.error?.detail ?? err?.message ?? 'Không lưu được');
        },
      });
  }

  /** Load list of saved plans from server. */
  loadSavedPlansList(): void {
    this.loadingSavedList.set(true);
    this.api.getSavedPlansList().subscribe({
      next: (res) => {
        this.savedPlansFromServer.set(res.items);
        this.loadingSavedList.set(false);
      },
      error: () => this.loadingSavedList.set(false),
    });
  }

  /** Restore a plan from server by id. */
  restorePlanFromServer(id: string): void {
    this.api.getSavedPlan(id).subscribe({
      next: (data) => {
        this.plan.set(data.plan);
        this.selectedCalendarId.set(data.plan.calendars[0]?.id ?? null);
        this.expandedStrategyId.set(null);
        this.contentTypeFilter.set('');
        const pr = data.profile;
        this.kidsPlanModel.set({
          location: pr.location,
          subNiche: pr.sub_niche,
          competitionLevel: pr.competition_level,
          mainGoal: pr.main_goal,
          currentClasses: pr.current_classes,
          avgStudentsPerClass: pr.avg_students_per_class,
          usp: pr.usp ?? '',
          pricingLevel: pr.pricing_level,
          brandStage: pr.brand_stage,
          tone: pr.tone,
        });
      },
      error: (err) => {
        this.errorMessage.set(err?.error?.detail ?? err?.message ?? 'Không tải được kế hoạch');
      },
    });
  }

  onSubmit(event: Event): void {
    event.preventDefault();
    submit(this.kidsForm, {
      action: async () => {
        await this.runPlanRequest();
      },
    });
  }

  /** Call API to generate plan (used when submit form or click Retry). */
  runPlanRequest(): Promise<void> {
    const m = this.kidsPlanModel();
    this.isLoading.set(true);
    this.errorMessage.set(null);
    this.plan.set(null);
    this.selectedCalendarId.set(null);
    this.expandedStrategyId.set(null);
    this.contentTypeFilter.set('');
    this.startLoadingAnimation();

    return new Promise<void>((resolve, reject) => {
      this.api
        .planKids({
          location: m.location,
          sub_niche: m.subNiche,
          competition_level: m.competitionLevel,
          main_goal: m.mainGoal,
          current_classes: m.currentClasses,
          avg_students_per_class: m.avgStudentsPerClass,
          usp: m.usp.trim() || null,
          pricing_level: m.pricingLevel,
          brand_stage: m.brandStage,
          tone: m.tone,
        })
        .subscribe({
          next: (res) => {
            this.stopLoadingAnimation();
            this.plan.set(res);
            this.selectedCalendarId.set(res.calendars[0]?.id ?? null);
            this.isLoading.set(false);
            resolve();
          },
          error: (err) => {
            this.stopLoadingAnimation();
            const detail: string = err?.error?.detail ?? err?.message ?? 'Lỗi không xác định';
            this.errorMessage.set(detail);
            this.isLoading.set(false);
            reject();
          },
        });
    });
  }

  private startLoadingAnimation(): void {
    let step = 0;
    this.loadingStep.set(LOADING_STEPS[0]);
    this.loadingInterval = setInterval(() => {
      step = (step + 1) % LOADING_STEPS.length;
      this.loadingStep.set(LOADING_STEPS[step]);
    }, 4000);
  }

  private stopLoadingAnimation(): void {
    if (this.loadingInterval !== null) {
      clearInterval(this.loadingInterval);
      this.loadingInterval = null;
    }
  }
}
