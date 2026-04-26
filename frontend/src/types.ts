export type CandidateState =
  | "pending"
  | "calling"
  | "screen_complete"
  | "advanced"
  | "rejected"
  | "failed";

export type CallState = "initiated" | "completed" | "failed" | "no_answer";

export interface StackRequirement {
  stack: string;
  min_yoe: number;
}

export interface CompBand {
  fixed_min: number;
  fixed_max: number;
  currency: string;
}

export interface LocationRequirement {
  mode: "onsite" | "hybrid" | "remote";
  city?: string | null;
}

export interface Campaign {
  id: string;
  role_title: string;
  stack_requirements: StackRequirement[];
  comp_band: CompBand;
  max_notice_days: number;
  location_requirement: LocationRequirement;
  work_auth_requirement: string;
  custom_questions: string[];
  created_at: string;
  updated_at: string;
}

export interface CampaignSummary {
  id: string;
  role_title: string;
  candidate_count: number;
  pending_count: number;
  created_at: string;
}

export interface CandidateListItem {
  id: string;
  name: string;
  phone_masked: string;
  state: CandidateState;
  fit_score: number | null;
  hard_dq_flag: boolean | null;
  updated_at: string;
}

export interface ScoreBreakdownItem {
  req: string;
  status: "pass" | "soft" | "fail";
  reason: string;
}

export interface CandidateDetail {
  id: string;
  campaign_id: string;
  name: string;
  phone: string;
  resume_link: string | null;
  state: CandidateState;
  fit_score: number | null;
  hard_dq_flag: boolean | null;
  score_breakdown: ScoreBreakdownItem[] | null;
  recruiter_decision: string | null;
  recruiter_note: string | null;
  decision_at: string | null;
  created_at: string;
  updated_at: string;
  campaign: { id: string; role_title: string } | null;
  call: {
    state: CallState;
    started_at: string | null;
    ended_at: string | null;
    transcript_text: string | null;
    transcript_url: string | null;
    recording_url: string | null;
  } | null;
  extraction: {
    current_comp: { fixed?: number; variable?: number; currency?: string } | null;
    expected_comp: {
      fixed?: number;
      variable?: number;
      currency?: string;
      negotiable?: boolean;
    } | null;
    notice_period_days: number | null;
    location_preference: { mode?: string; preferred_city?: string } | null;
    work_auth: string | null;
    stack_experience: { stack: string; yoe: number; depth: string }[] | null;
    interest_level: number | null;
    custom_answers: Record<string, string> | null;
  } | null;
}
