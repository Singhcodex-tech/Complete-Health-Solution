const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

function paymentQuery(f: PaymentFilters): string {
  const search = new URLSearchParams();
  Object.entries(f).forEach(([k, v]) => {
    if (v !== undefined && v !== "" && v !== null) search.set(k, String(v));
  });
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

async function request<T>(
  path: string,
  options: RequestInit & { token?: string } = {}
): Promise<T> {
  const { token, headers, ...rest } = options;

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
  });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      detail = data.detail ?? detail;
    } catch {
      // response wasn't JSON — keep statusText
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export type UserRole = "admin" | "doctor" | "patient" | "nurse" | "rider";

export type AuthResponse = {
  access_token: string;
  token_type: string;
  role: UserRole;
  full_name: string;
  user_id: string;
};

export type CurrentUser = {
  id: string;
  full_name: string;
  email: string;
  phone: string;
  role: UserRole;
  is_active: boolean;
  phone_verified: boolean;
  created_at: string;
};

export type Doctor = {
  id: string;
  speciality: string;
  experience_years: number;
  languages: string;
  consultation_fee: number;
  rating: number;
  is_online: boolean;
  bio: string | null;
  user: CurrentUser;
};

export type Booking = {
  id: string;
  patient_id: string;
  doctor_id: string | null;
  service_slug: string;
  preferred_date: string;
  preferred_time: string;
  is_emergency: boolean;
  notes: string | null;
  status: "pending" | "confirmed" | "in_progress" | "completed" | "cancelled";
  created_at: string;
  patient_name?: string | null;
  patient_phone?: string | null;
  patient_email?: string | null;
  doctor_name?: string | null;
  payment: PaymentBrief | null;
};

export type BookingStatus = Booking["status"];

export type LabTest = {
  id: string;
  company_id: string;
  name: string;
  category: string;
  price: number;
  turnaround: string;
};

export type LabCompany = {
  id: string;
  slug: string;
  name: string;
  tagline: string;
  established: string;
  labs_count: string;
  address?: string;
  contact_phone?: string;
  tests: LabTest[];
};

export type LabImportResult = {
  detected_columns: Record<string, string>;
  total_rows: number;
  imported_count: number;
  skipped: { row: number; reason: string }[];
};

export type LoginOTPPending = {
  otp_required: true;
  user_id: string;
  role: UserRole | null;
  message: string;
};

export type LoginResult = AuthResponse | LoginOTPPending;

export type OrderStatus =
  | "pending"
  | "assigned"
  | "picked_up"
  | "at_lab"
  | "completed"
  | "cancelled";

export type OTPPurpose = "rider_login" | "pickup" | "lab_dropoff";

export type OrderItem = {
  id: string;
  lab_test_id: string;
  lab_company_id: string;
  lab_company_name: string;
  test_name: string;
  price: number;
};

export type OrderLabDropoff = {
  lab_company_id: string;
  lab_company_name: string;
  verified_at: string | null;
  lab_address?: string;
  lab_contact_phone?: string;
};

export type RiderIssueReason =
  | "patient_unavailable"
  | "wrong_address"
  | "patient_cancelled"
  | "lab_closed"
  | "other";

export type PaymentMethod = "cod" | "online";
export type PaymentStatus = "pending" | "paid" | "failed" | "refunded" | "cancelled";

/** Embedded in every order. */
export type PaymentBrief = {
  id: string;
  receipt_no: string;
  method: PaymentMethod;
  status: PaymentStatus;
  amount: number;
  amount_paise: number;
  paid_at: string | null;
};

export type Payment = PaymentBrief & {
  order_id: string | null;
  booking_id: string | null;
  currency: string;
  provider: string | null;
  attempts: number;
  failure_reason: string | null;
  created_at: string;
  refunded_at: string | null;
};

export type PaymentAdmin = Payment & {
  patient_name: string;
  patient_phone: string;
  patient_email: string;
  kind: "order" | "booking";
  item_label: string;
  order_status: string;
  order_ref: string;
  test_count: number;
  lab_names: string[];
  pickup_date: string | null;
  provider_order_id: string | null;
  provider_payment_id: string | null;
  collected_by_name: string | null;
  note: string | null;
  refund_reason: string | null;
};

export type PaymentEvent = {
  id: string;
  event: string;
  actor_name: string | null;
  actor_role: string | null;
  detail: string | null;
  created_at: string;
};

export type PaymentAdminDetail = PaymentAdmin & { events: PaymentEvent[] };

export type PaymentList = {
  items: PaymentAdmin[];
  total: number;
  page: number;
  page_size: number;
};

export type PaymentSummary = {
  total_payments: number;
  paid_total: number;
  paid_online_total: number;
  paid_cod_total: number;
  cod_to_collect_total: number;
  cod_to_collect_count: number;
  online_pending_total: number;
  online_pending_count: number;
  failed_count: number;
  refunded_total: number;
  refunded_count: number;
};

export type PaymentFilters = {
  status?: PaymentStatus;
  method?: PaymentMethod;
  q?: string;
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
};

export type StartPayment = {
  payment_id: string;
  provider: string;
  provider_order_id: string;
  key_id: string;
  amount_paise: number;
  currency: string;
  receipt_no: string;
  prefill_name: string;
  prefill_email: string;
  prefill_phone: string;
};

export type Order = {
  id: string;
  patient_id: string;
  rider_id: string | null;
  pickup_address: string;
  pickup_date: string;
  pickup_time: string;
  notes: string | null;
  total_amount: number;
  status: OrderStatus;
  created_at: string;
  picked_up_at: string | null;
  at_lab_at: string | null;
  completed_at: string | null;
  patient_name?: string | null;
  patient_phone?: string | null;
  rider_issue?: string | null;
  rider_issue_at?: string | null;
  items: OrderItem[];
  lab_dropoffs: OrderLabDropoff[];
  payment: PaymentBrief | null;
};

export type Rider = {
  id: string;
  full_name: string;
  email: string;
  phone: string;
  is_active: boolean;
};

export type AnalyticsSummary = {
  total_orders: number;
  total_revenue: number;
  orders_by_status: Record<string, number>;
  revenue_by_lab: Record<string, number>;
  rider_performance: {
    rider_id: string;
    rider_name: string;
    orders_assigned: number;
    orders_completed: number;
    revenue_handled: number;
  }[];
};

export type PriceUploadError = { row: number; column: string; reason: string };

export type PriceUploadReport = {
  layout: "wide" | "long";
  dry_run: boolean;
  committed: boolean;
  message: string;
  summary: {
    prices_updated: number;
    branches: number;
    new: number;
    changed: number;
    unchanged: number;
    errors: number;
    new_branches: number;
    new_tests: number;
    unmatched_tests: number;
    big_changes: number;
  };
  errors: PriceUploadError[];
  errors_truncated: boolean;
  unmatched_tests: {
    name: string;
    count: number;
    rows: number[];
    suggestions: { id: string; name: string }[];
  }[];
  branches: { name: string; pin_code: string; prices: number; is_new: boolean }[];
  preview_rows: {
    lab: string;
    pin_code: string;
    test: string;
    price: number;
    old_price: number | null;
    status: "new" | "changed" | "unchanged";
    row: number;
    column: string;
    change_pct: number | null;
    warning: boolean;
  }[];
};

export type UploadJob = {
  id: string;
  kind: "preview" | "commit" | "undo";
  status: "queued" | "running" | "done" | "failed" | "undone";
  progress: number;
  stage: string;
  filename: string;
  message: string | null;
  error: string | null;
  /** PriceUploadReport for preview/commit jobs; { message, restored, removed, skipped } for undo */
  report: (PriceUploadReport & Record<string, unknown>) | null;
  created_at: string;
  finished_at: string | null;
};

export type UploadHistoryItem = {
  id: string;
  kind: "commit" | "undo";
  status: UploadJob["status"];
  filename: string;
  by: string | null;
  message: string | null;
  error: string | null;
  created_at: string;
  finished_at: string | null;
  can_undo: boolean;
};

export type TestListImportResult = {
  committed: boolean;
  total_rows: number;
  added: number;
  already_existed: number;
  duplicates_in_file: number;
  blank_rows: number;
  too_long_rows: number[];
  master_total: number;
  sample_new: string[];
};

export type CompareBranch = {
  id: string;
  name: string;
  pin_code: string;
  match: "exact" | "nearby";
  distance_km: number | null;
  last_updated: string | null;
  test_count: number;
};

export type CompareRow = {
  test_id: string;
  test_name: string;
  category: string;
  prices: Record<string, number>; // lab_id -> price; missing = not offered
};

export type CompareResponse = {
  pin_code: string;
  branches: CompareBranch[];
  rows: CompareRow[];
  total_tests: number;
  page: number;
  page_size: number;
  categories: string[];
};

export type ReverseGeo = {
  pin_code: string;
  area: string | null;
  city: string | null;
  state: string | null;
};

export type TestSuggestion = { id: string; name: string };

export type PriceSearchResult = {
  lab_id: string;
  lab_name: string;
  pin_code: string;
  price: number;
  match: "exact" | "nearby" | "any";
  distance_km: number | null;
  updated_at: string;
};

export type PriceSearchResponse = {
  test: TestSuggestion;
  pin_code: string | null;
  results: PriceSearchResult[];
};

export type LabBranch = {
  id: string;
  name: string;
  pin_code: string;
  match: "exact" | "nearby";
  test_count: number;
};

export type LabBranchDetail = {
  id: string;
  name: string;
  pin_code: string;
  last_updated: string | null;
  tests: { test_id: string; test_name: string; price: number }[];
};

async function jobRequest<T>(
  path: string,
  token: string,
  form?: FormData,
  method: "GET" | "POST" = "POST"
): Promise<T> {
  const res = await fetch(`${API_BASE_URL}/api/v1/price-uploads${path}`, {
    method,
    headers: { Authorization: `Bearer ${token}` }, // no Content-Type: browser sets multipart boundary
    body: method === "POST" ? form ?? new FormData() : undefined,
  });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      // not JSON
    }
    throw new ApiError(typeof detail === "string" ? detail : "Request failed", res.status);
  }
  return res.json();
}

export const api = {
  auth: {
    register: (payload: {
      full_name: string;
      email: string;
      phone: string;
      password: string;
      role?: UserRole;
    }) =>
      request<AuthResponse>("/api/v1/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    login: (payload: { email: string; password: string }) =>
      request<LoginResult>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    verifyLoginOtp: (payload: { user_id: string; code: string }) =>
      request<AuthResponse>("/api/v1/auth/verify-login-otp", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    me: (token: string) =>
      request<CurrentUser>("/api/v1/auth/me", { token }),

    forgotPassword: (payload: { email: string }) =>
      request<{ message: string }>("/api/v1/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    resetPassword: (payload: { email: string; code: string; new_password: string }) =>
      request<{ message: string }>("/api/v1/auth/reset-password", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    sendPhoneOtp: (token: string) =>
      request<{ message: string }>("/api/v1/auth/phone/send-otp", {
        method: "POST",
        token,
      }),

    verifyPhone: (token: string, code: string) =>
      request<CurrentUser>("/api/v1/auth/phone/verify", {
        method: "POST",
        token,
        body: JSON.stringify({ code }),
      }),
  },

  patients: {
    me: (token: string) =>
      request<{
        id: string;
        age: number | null;
        gender: string | null;
        address: string | null;
        city: string | null;
        pincode: string | null;
        blood_group: string | null;
      }>("/api/v1/patients/me", { token }),

    updateMe: (
      token: string,
      payload: {
        age?: number;
        gender?: string;
        address?: string;
        city?: string;
        pincode?: string;
        blood_group?: string;
      }
    ) =>
      request<unknown>("/api/v1/patients/me", {
        method: "PUT",
        token,
        body: JSON.stringify(payload),
      }),
  },

  doctors: {
    list: (params?: { speciality?: string; online_only?: boolean }) => {
      const search = new URLSearchParams();
      if (params?.speciality) search.set("speciality", params.speciality);
      if (params?.online_only) search.set("online_only", "true");
      const qs = search.toString();
      return request<Doctor[]>(`/api/v1/doctors/${qs ? `?${qs}` : ""}`);
    },

    adminList: (token: string) => request<Doctor[]>("/api/v1/doctors/admin", { token }),

    adminCreate: (
      token: string,
      payload: {
        full_name: string;
        email: string;
        phone: string;
        password: string;
        speciality: string;
        experience_years?: number;
        languages?: string;
        consultation_fee?: number;
        is_online?: boolean;
        bio?: string;
      }
    ) =>
      request<Doctor>("/api/v1/doctors/admin", {
        method: "POST",
        token,
        body: JSON.stringify(payload),
      }),

    adminUpdate: (
      token: string,
      doctorId: string,
      payload: Partial<{
        full_name: string;
        email: string;
        phone: string;
        speciality: string;
        experience_years: number;
        languages: string;
        consultation_fee: number;
        is_online: boolean;
        bio: string;
      }>
    ) =>
      request<Doctor>(`/api/v1/doctors/admin/${doctorId}`, {
        method: "PUT",
        token,
        body: JSON.stringify(payload),
      }),

    adminDelete: (token: string, doctorId: string) =>
      request<void>(`/api/v1/doctors/admin/${doctorId}`, { method: "DELETE", token }),
  },

  bookings: {
    create: (
      token: string,
      payload: {
        service_slug: string;
        preferred_date: string;
        preferred_time: string;
        is_emergency?: boolean;
        notes?: string;
        doctor_id?: string;
        payment_method?: PaymentMethod;
      }
    ) =>
      request<Booking>("/api/v1/bookings/", {
        method: "POST",
        token,
        body: JSON.stringify(payload),
      }),

    mine: (token: string) =>
      request<Booking[]>("/api/v1/bookings/me", { token }),

    /** Admin: every booking, newest first, with patient contact details. */
    all: (token: string) => request<Booking[]>("/api/v1/bookings/", { token }),

    /** Admin: move a booking to a new status (the patient is notified by email). */
    updateStatus: (token: string, bookingId: string, status: BookingStatus) =>
      request<Booking>(`/api/v1/bookings/${bookingId}/status`, {
        method: "PATCH",
        token,
        body: JSON.stringify({ status }),
      }),

    /** Starting price in rupees for each service that takes payment at booking. */
    pricing: () => request<Record<string, number>>("/api/v1/bookings/pricing"),
  },

  labs: {
    list: () => request<LabCompany[]>("/api/v1/labs/"),

    createCompany: (
      token: string,
      payload: {
        slug: string;
        name: string;
        tagline?: string;
        established?: string;
        labs_count?: string;
        address?: string;
        contact_phone?: string;
      }
    ) =>
      request<LabCompany>("/api/v1/labs/", { method: "POST", token, body: JSON.stringify(payload) }),

    updateCompany: (
      token: string,
      companyId: string,
      payload: Partial<{
        name: string;
        tagline: string;
        established: string;
        labs_count: string;
        address: string;
        contact_phone: string;
      }>
    ) =>
      request<LabCompany>(`/api/v1/labs/${companyId}`, {
        method: "PUT",
        token,
        body: JSON.stringify(payload),
      }),

    deleteCompany: (token: string, companyId: string) =>
      request<void>(`/api/v1/labs/${companyId}`, { method: "DELETE", token }),

    createTest: (
      token: string,
      companyId: string,
      payload: { name: string; category: string; price: number; turnaround?: string }
    ) =>
      request<LabTest>(`/api/v1/labs/${companyId}/tests`, {
        method: "POST",
        token,
        body: JSON.stringify(payload),
      }),

    updateTest: (
      token: string,
      testId: string,
      payload: Partial<{ name: string; category: string; price: number; turnaround: string }>
    ) =>
      request<LabTest>(`/api/v1/labs/tests/${testId}`, {
        method: "PUT",
        token,
        body: JSON.stringify(payload),
      }),

    deleteTest: (token: string, testId: string) =>
      request<void>(`/api/v1/labs/tests/${testId}`, { method: "DELETE", token }),

    importTests: async (token: string, companyId: string, file: File): Promise<LabImportResult> => {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${API_BASE_URL}/api/v1/labs/${companyId}/tests/import`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });
      if (!res.ok) {
        let detail = res.statusText;
        try {
          const data = await res.json();
          detail = data.detail ?? detail;
        } catch {
          // not JSON, keep statusText
        }
        throw new ApiError(detail, res.status);
      }
      return res.json();
    },
  },

  geo: {
    reverse: (lat: number, lon: number) =>
      request<ReverseGeo>(`/api/v1/geo/reverse?lat=${lat}&lon=${lon}`),
  },

  prices: {
    startUpload: (
      token: string,
      file: File,
      opts: { mode: "preview" | "commit"; autoCreateTests: boolean; allowPartial?: boolean }
    ) => {
      const form = new FormData();
      form.append("file", file);
      form.append("mode", opts.mode);
      form.append("auto_create_tests", String(opts.autoCreateTests));
      form.append("allow_partial", String(!!opts.allowPartial));
      return jobRequest<UploadJob>("/jobs", token, form);
    },

    commitPreview: (token: string, previewJobId: string, allowPartial: boolean) => {
      const form = new FormData();
      form.append("allow_partial", String(allowPartial));
      return jobRequest<UploadJob>(`/jobs/${previewJobId}/commit`, token, form);
    },

    getJob: (token: string, jobId: string) =>
      jobRequest<UploadJob>(`/jobs/${jobId}`, token, undefined, "GET"),

    uploadHistory: (token: string) =>
      jobRequest<UploadHistoryItem[]>("/jobs?limit=15", token, undefined, "GET"),

    undoUpload: (token: string, jobId: string) =>
      jobRequest<UploadJob>(`/jobs/${jobId}/undo`, token),

    addAlias: (token: string, alias: string, testId: string) =>
      request<{ alias: string; test_id: string }>("/api/v1/price-uploads/aliases", {
        method: "POST",
        token,
        body: JSON.stringify({ alias, test_id: testId }),
      }),

    importTestList: async (
      token: string,
      file: File,
      dryRun: boolean
    ): Promise<TestListImportResult> => {
      const form = new FormData();
      form.append("file", file);
      form.append("dry_run", String(dryRun));
      const res = await fetch(`${API_BASE_URL}/api/v1/price-uploads/tests`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: form,
      });
      if (!res.ok) {
        let detail = res.statusText;
        try {
          detail = (await res.json()).detail ?? detail;
        } catch {
          // not JSON
        }
        throw new ApiError(typeof detail === "string" ? detail : "Import failed", res.status);
      }
      return res.json();
    },

    compare: (
      pinCode: string,
      opts: { q?: string; category?: string; page?: number; pageSize?: number } = {}
    ) => {
      const qs = new URLSearchParams({ pin_code: pinCode });
      if (opts.q) qs.set("q", opts.q);
      if (opts.category && opts.category !== "All") qs.set("category", opts.category);
      if (opts.page) qs.set("page", String(opts.page));
      if (opts.pageSize) qs.set("page_size", String(opts.pageSize));
      return request<CompareResponse>(`/api/v1/prices/compare?${qs}`);
    },

    suggestTests: (q: string) =>
      request<TestSuggestion[]>(`/api/v1/prices/tests?q=${encodeURIComponent(q)}`),

    search: (testId: string, pinCode?: string) => {
      const qs = new URLSearchParams({ test_id: testId });
      if (pinCode) qs.set("pin_code", pinCode);
      return request<PriceSearchResponse>(`/api/v1/prices/search?${qs}`);
    },

    labsByPin: (pinCode: string) =>
      request<LabBranch[]>(`/api/v1/prices/labs?pin_code=${encodeURIComponent(pinCode)}`),

    labDetail: (labId: string) => request<LabBranchDetail>(`/api/v1/prices/labs/${labId}`),
  },

  payments: {
    mine: (token: string) => request<Payment[]>("/api/v1/payments/me", { token }),

    start: (token: string, id: string) =>
      request<StartPayment>(`/api/v1/payments/${id}/start`, { method: "POST", token }),

    /** Test gateway only: simulates the customer paying; real gateways skip this. */
    mockPay: (token: string, id: string) =>
      request<{ provider_payment_id: string; provider_signature: string }>(
        `/api/v1/payments/${id}/mock-pay`,
        { method: "POST", token }
      ),

    verify: (token: string, id: string, body: { provider_payment_id: string; provider_signature: string }) =>
      request<Payment>(`/api/v1/payments/${id}/verify`, {
        method: "POST",
        token,
        body: JSON.stringify(body),
      }),

    fail: (token: string, id: string, reason?: string) =>
      request<Payment>(`/api/v1/payments/${id}/fail`, {
        method: "POST",
        token,
        body: JSON.stringify({ reason }),
      }),

    changeMethod: (token: string, id: string, method: PaymentMethod) =>
      request<Payment>(`/api/v1/payments/${id}/change-method`, {
        method: "POST",
        token,
        body: JSON.stringify({ method }),
      }),

    collect: (token: string, id: string, note?: string) =>
      request<Payment>(`/api/v1/payments/${id}/collect`, {
        method: "POST",
        token,
        body: JSON.stringify({ note }),
      }),

    adjustAmount: (token: string, id: string, amount: number, reason: string) =>
      request<Payment>(`/api/v1/payments/${id}/adjust-amount`, {
        method: "POST",
        token,
        body: JSON.stringify({ amount, reason }),
      }),

    refund: (token: string, id: string, reason: string) =>
      request<Payment>(`/api/v1/payments/${id}/refund`, {
        method: "POST",
        token,
        body: JSON.stringify({ reason }),
      }),

    adminList: (token: string, f: PaymentFilters = {}) =>
      request<PaymentList>(`/api/v1/payments/admin/list${paymentQuery(f)}`, { token }),

    adminSummary: (token: string, f: Pick<PaymentFilters, "date_from" | "date_to"> = {}) =>
      request<PaymentSummary>(`/api/v1/payments/admin/summary${paymentQuery(f)}`, { token }),

    adminDetail: (token: string, id: string) =>
      request<PaymentAdminDetail>(`/api/v1/payments/admin/${id}`, { token }),

    /** Downloads the filtered payments as a CSV file (needs the auth header, so not a plain link). */
    exportCsv: async (token: string, f: PaymentFilters = {}) => {
      const { page: _p, page_size: _s, ...filters } = f;
      void _p;
      void _s;
      const res = await fetch(`${API_BASE_URL}/api/v1/payments/admin/export.csv${paymentQuery(filters)}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new ApiError("Couldn't export payments.", res.status);
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.href = url;
      a.download = "genki-payments.csv";
      a.click();
      URL.revokeObjectURL(url);
    },
  },

  orders: {
    create: (
      token: string,
      payload: {
        lab_test_ids?: string[];
        branch_items?: { lab_id: string; test_id: string }[];
        pickup_address: string;
        pickup_date: string;
        pickup_time: string;
        notes?: string;
        payment_method?: PaymentMethod;
      }
    ) =>
      request<Order>("/api/v1/orders/", { method: "POST", token, body: JSON.stringify(payload) }),

    mine: (token: string) => request<Order[]>("/api/v1/orders/me", { token }),

    all: (token: string, params?: { status?: OrderStatus; rider_id?: string }) => {
      const search = new URLSearchParams();
      if (params?.status) search.set("status_filter", params.status);
      if (params?.rider_id) search.set("rider_id", params.rider_id);
      const qs = search.toString();
      return request<Order[]>(`/api/v1/orders/${qs ? `?${qs}` : ""}`, { token });
    },

    assignRider: (token: string, orderId: string, riderId: string) =>
      request<Order>(`/api/v1/orders/${orderId}/assign`, {
        method: "PATCH",
        token,
        body: JSON.stringify({ rider_id: riderId }),
      }),

    complete: (token: string, orderId: string) =>
      request<Order>(`/api/v1/orders/${orderId}/complete`, { method: "PATCH", token }),

    analytics: (token: string) =>
      request<AnalyticsSummary>("/api/v1/orders/analytics/summary", { token }),

    riderMine: (token: string) => request<Order[]>("/api/v1/orders/rider/me", { token }),

    reportIssue: (token: string, orderId: string, reason: RiderIssueReason, note?: string) =>
      request<Order>(`/api/v1/orders/${orderId}/rider/issue`, {
        method: "POST",
        token,
        body: JSON.stringify({ reason, note: note || null }),
      }),

    requestOtp: (token: string, orderId: string, purpose: OTPPurpose, labCompanyId?: string) =>
      request<{ message: string }>(`/api/v1/orders/${orderId}/otp/request`, {
        method: "POST",
        token,
        body: JSON.stringify({ purpose, lab_company_id: labCompanyId ?? null }),
      }),

    verifyOtp: (
      token: string,
      orderId: string,
      purpose: OTPPurpose,
      code: string,
      labCompanyId?: string
    ) =>
      request<{ message: string; order_status: OrderStatus | null }>(
        `/api/v1/orders/${orderId}/otp/verify`,
        {
          method: "POST",
          token,
          body: JSON.stringify({ purpose, code, lab_company_id: labCompanyId ?? null }),
        }
      ),
  },

  riders: {
    list: (token: string) => request<Rider[]>("/api/v1/users/riders", { token }),

    create: (
      token: string,
      payload: { full_name: string; email: string; phone: string; password: string }
    ) =>
      request<Rider>("/api/v1/users/riders", { method: "POST", token, body: JSON.stringify(payload) }),

    deactivate: (token: string, riderId: string) =>
      request<Rider>(`/api/v1/users/riders/${riderId}/deactivate`, { method: "PATCH", token }),
  },
};

export { API_BASE_URL };
