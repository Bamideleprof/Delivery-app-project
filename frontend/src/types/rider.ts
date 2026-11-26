export type ApprovalStatus = 'pending' | 'approved' | 'rejected' | 'suspended';

export interface RiderProfile {
  id: string;
  user_id: string;
  id_type: 'nin' | 'voters_card' | 'drivers_license' | 'passport';
  id_number: string;
  user_phone?: string;
  id_photo_url: string;
  selfie_url: string;
  has_drivers_license: boolean;
  bike_plate_number: string;
  bike_photo_url: string;
  approval_status: ApprovalStatus;
  rejection_reason: string | null;
  is_online: boolean;
  is_available: boolean;
  rating_avg: string;
  total_trips: number;
}

export interface RiderApplyPayload {
  id_type: 'nin' | 'voters_card' | 'drivers_license' | 'passport';
  id_number: string;
  id_photo_url: string;
  selfie_url: string;
  has_drivers_license: boolean;
  bike_plate_number: string;
  bike_photo_url: string;
}