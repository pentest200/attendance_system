export type ActivityQuestion = {
  sessionToken: string;
  question: string;
  options: string[];
};

export type AttendanceResult = {
  status: "PRESENT" | "ABSENT";
  confidence: number;
  breakdown: Record<string, number>;
  notes: string[];
};

export type ClientLocation = {
  lat: number;
  lon: number;
  accuracyMeters?: number;
};

export type EnrollmentResult = {
  studentId: string;
  embeddingSize: number;
  status: "ENROLLED" | "UPDATED";
};

export type SessionCreateResult = {
  sessionToken: string;
  expiresAt: string;
};
