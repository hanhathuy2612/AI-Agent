export type KidsSubNiche = 'kindergarten' | 'primary' | 'teen';
export type KidsCompetitionLevel = 'low' | 'medium' | 'high';
export type KidsMainGoal = 'new_enrollments' | 'fill_existing_classes' | 'retention_upsell';
export type KidsPricingLevel = 'low' | 'medium' | 'high';
export type KidsBrandStage = 'new' | 'growing' | 'established';
export type KidsTone = 'friendly' | 'parent_focus' | 'teacher_voice';

export interface KidsPlanRequest {
  location: string;
  sub_niche: KidsSubNiche;
  competition_level: KidsCompetitionLevel;
  main_goal: KidsMainGoal;
  current_classes: number;
  avg_students_per_class: number;
  usp?: string | null;
  pricing_level: KidsPricingLevel;
  brand_stage: KidsBrandStage;
  tone: KidsTone;
}

export interface KidsStrategyPillarOption {
  name: string;
  description: string;
  angles: string[];
}

export interface KidsStrategyOption {
  id: string;
  name: string;
  main_goal: string;
  core_message: string;
  target_parent: string;
  pillars: KidsStrategyPillarOption[];
}

export interface KidsCalendarDayEntry {
  day: number;
  content_type: string;
  pillar: string;
  objective: string;
  idea: string;
}

export type KidsFrequencyLevel = 'low' | 'high';

export interface KidsCalendarOption {
  id: string;
  label: string;
  frequency_level: KidsFrequencyLevel;
  posts_per_week: number;
  days: KidsCalendarDayEntry[];
}

export interface KidsContentPlanResponse {
  profile: Record<string, unknown>;
  strategies: KidsStrategyOption[];
  calendars: KidsCalendarOption[];
}

// Post templates (khung bài) and drafts (full bài)
export interface PostTemplateOption {
  id: string;
  version_label: string;
  hook: string;
  main_points: string[];
  cta: string;
  visual_idea: string;
  hashtags: string[];
}

export interface KidsPostTemplatesRequest {
  profile: KidsPlanRequest;
  day_entry: KidsCalendarDayEntry;
  num_versions?: number;
}

export interface KidsPostTemplatesResponse {
  post_templates: PostTemplateOption[];
}

export interface PostDraft {
  version_label: string;
  body: string;
  hashtags: string[];
}

export interface KidsPostDraftRequest {
  profile: KidsPlanRequest;
  day_entry: KidsCalendarDayEntry;
  template?: PostTemplateOption | null;
  num_versions?: number;
}

export interface KidsPostDraftResponse {
  drafts: PostDraft[];
}

// Save plan to server (PostgreSQL)
export interface KidsPlanSaveRequest {
  plan: KidsContentPlanResponse;
  profile: KidsPlanRequest;
  title?: string | null;
}

export interface KidsPlanSaveResponse {
  id: string;
  saved_at: string;
}

export interface SavedPlanItem {
  id: string;
  title: string;
  created_at?: string | null;
}

export interface SavedPlanListResponse {
  items: SavedPlanItem[];
}

export interface SavedPlanDetailResponse {
  id: string;
  title: string;
  profile: KidsPlanRequest;
  plan: KidsContentPlanResponse;
  created_at?: string | null;
}
