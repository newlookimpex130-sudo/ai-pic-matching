export type AuthStatus = {
  connected: boolean;
  configured: boolean;
  email?: string | null;
  message?: string | null;
};

export type DriveFolder = {
  id: string;
  name: string;
  fileCount?: number | null;
  mimeType: string;
  modifiedTime?: string | null;
};

export type DriveImage = {
  id: string;
  name: string;
  mimeType: string;
  size?: number | null;
  modifiedTime?: string | null;
};

export type SelfieResult = {
  selfie_id: string;
  face_detected: boolean;
  width: number;
  height: number;
  quality: { passed: boolean; issues: string[]; sharpness?: number };
  preview_url: string;
};

export type PeopleMember = {
  image_id: string;
  name: string;
  face_index: number;
  x: number; y: number; w: number; h: number;
  image_url: string;
};

export type PeopleCluster = {
  id: string;
  name: string | null;
  title: string;
  photo_count: number;
  member_count: number;
  representative_image_url: string;
  representative: { image_id: string; name: string; face_index: number; x: number; y: number; w: number; h: number; image_url?: string };
  members: PeopleMember[];
};

export type ScanState =
  | "pending"
  | "discovering"
  | "processing"
  | "completed"
  | "partially_completed"
  | "failed"
  | "cancelled";

export type ScanProgress = {
  job_id: string;
  state: ScanState;
  total_images: number;
  processed_images: number;
  remaining_images: number;
  faces_detected: number;
  matching_photos: number;
  failed_images: number;
  percent: number;
  message?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
};

export type Match = {
  id: string;
  image_id: string;
  name: string;
  confidence: number;
  modified_time?: string | null;
  review_status: "pending" | "confirmed" | "dismissed";
  image_url: string;
};

export type Paginated<T> = {
  items: T[];
  next_page_token?: string | null;
  total?: number | null;
};
