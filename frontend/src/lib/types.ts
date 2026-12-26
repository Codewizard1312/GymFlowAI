export interface Gym {
  id: string;
  name: string;
  slug: string;
  city: string;
  currency: "INR" | "USD" | "EUR" | "GBP";
  timezone: string;
}

export interface User {
  id: string;
  gym_id: string;
  member_id?: string | null;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export interface IntegrationFlags {
  openai_live: boolean;
  razorpay_live: boolean;
  email_resend_live: boolean;
  whatsapp_twilio_live: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
  gym: Gym;
}

export interface Plan {
  id: string;
  gym_id: string;
  name: string;
  price: number;
  duration_days: number;
  description: string;
  features: string[];
  is_active: boolean;
}

export interface Member {
  id: string;
  gym_id: string;
  plan_id: string | null;
  plan_name: string | null;
  full_name: string;
  email: string;
  phone: string;
  age: number | null;
  goal: string;
  status: "active" | "expired" | "frozen" | "cancelled";
  joined_at: string;
  membership_expires_at: string | null;
  monthly_fee: number;
  total_visits: number;
  last_visit_at: string | null;
  pt_sessions_used: number;
  complaints_count: number;
  churn_probability: number | null;
  churn_risk_tier: "low" | "medium" | "high" | null;
}

export interface ClassBookingItem {
  id: string;
  member_id: string;
  member_name: string;
  status: string;
  created_at: string;
}

export interface ClassSession {
  id: string;
  gym_id: string;
  title: string;
  category: string;
  instructor_name: string;
  room: string;
  starts_at: string;
  duration_minutes: number;
  capacity: number;
  confirmed_count: number;
  waitlisted_count: number;
  bookings: ClassBookingItem[];
}

export interface Payment {
  id: string;
  gym_id: string;
  member_id: string;
  member_name: string | null;
  plan_id: string | null;
  amount: number;
  currency: string;
  provider: string;
  provider_order_id: string | null;
  provider_payment_id: string | null;
  idempotency_key: string;
  status: "pending" | "paid" | "failed" | "refunded";
  signature_verified: boolean;
  paid_at: string | null;
  created_at: string;
}

export interface DashboardSummary {
  kpis: {
    total_members: number;
    active_members: number;
    expired_members: number;
    high_risk_members: number;
    mrr: number;
    total_revenue: number;
    revenue_30d: number;
    churn_rate_pct: number;
    checkins_7d: number;
    class_occupancy_pct: number;
    unread_notifications: number;
  };
  attendance_trend_7d: { date: string; checkins: number }[];
  revenue_trend_6m: { month: string; revenue: number }[];
  revenue_by_plan: { plan: string; revenue: number }[];
  high_risk_preview: {
    id: string;
    full_name: string;
    email: string;
    churn_probability: number | null;
    churn_risk_tier: string | null;
    monthly_fee: number;
  }[];
}

export interface NotificationItem {
  id: string;
  gym_id: string;
  member_id: string | null;
  channel: string;
  category: string;
  title: string;
  message: string;
  dedupe_key: string;
  is_read: boolean;
  delivery_status: string;
  created_at: string;
}

export interface AutomationRun {
  id: string;
  job_name: string;
  status: string;
  items_scanned: number;
  notifications_created: number;
  duplicates_skipped: number;
  summary: string;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface WorkoutPlanResponse {
  id?: string;
  title: string;
  generator_source: string;
  note: string;
  progression_strategy: string;
  goal_guidance: string;
  sessions: {
    day: string;
    exercises: { name: string; sets_reps: string; rest: string; focus: string }[];
  }[];
}

export interface NutritionResponse {
  bmr_kcal: number;
  tdee_kcal: number;
  target_calories_kcal: number;
  macros: { protein_g: number; carbs_g: number; fat_g: number };
  hydration_liters: number;
  formula: string;
  disclaimer: string;
}

export interface CvAngleResponse {
  id?: string;
  exercise: string;
  joint_label: string;
  joint_angle_deg: number;
  stage: "up" | "down" | "neutral";
  rep_completed: boolean;
  form_score: number;
  cues: string[];
  thresholds: { down_deg: number; up_deg: number };
  engine: string;
}

export interface CvImageResponse {
  id?: string;
  exercise: string;
  mode: string;
  width: number;
  height: number;
  mean_brightness: number;
  contrast_std: number;
  sharpness_index: number;
  form_score: number;
  cues: string[];
  note: string;
}
export interface PortalMeResponse {
  gym: { id: string; name: string; slug: string; city: string; currency: string } | null;
  member: {
    id: string;
    full_name: string;
    email: string;
    phone: string;
    goal: string;
    status: string;
    plan_name: string;
    membership_expires_at: string | null;
    days_remaining: number | null;
    total_visits: number;
    last_visit_at: string | null;
  };
  recent_checkins: { id: string; checked_in_at: string; source: string }[];
}

export interface PortalClassItem {
  id: string;
  title: string;
  category: string;
  instructor_name: string;
  room: string;
  starts_at: string;
  duration_minutes: number;
  capacity: number;
  confirmed_count: number;
  waitlisted_count: number;
  my_booking_id: string | null;
  my_status: "confirmed" | "waitlisted" | null;
}

export interface PortalPaymentItem {
  id: string;
  amount: number;
  currency: string;
  provider: string;
  status: string;
  signature_verified: boolean;
  provider_payment_id: string | null;
  paid_at: string | null;
  created_at: string;
}

export interface PortalNotificationItem {
  id: string;
  category: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}