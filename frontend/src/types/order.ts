export type OrderStatus =
  | 'requested'
  | 'negotiating'
  | 'agreed'
  | 'paid'
  | 'picked_up'
  | 'in_transit'
  | 'delivered'
  | 'completed'
  | 'disputed'
  | 'cancelled'
  | 'failed'
  | 'expired'
  | 'refunded';

export type ItemSize = 'small' | 'medium' | 'large';

export interface Order {
  id: string;
  order_code: string;
  buyer_id: string;
  rider_id: string | null;
  pickup_address: string;
  dropoff_address: string;
  recipient_name: string;
  recipient_phone: string;
  item_description: string;
  item_size: ItemSize;
  proposed_price: string;
  agreed_price: string | null;
  status: OrderStatus;
  created_at: string;
  delivery_qr_token?: string | null;
  rider_marked_arrived_at?: string | null;
  dispute_reason?: string | null;
  dispute_resolved_at?: string | null;
  dispute_resolution_notes?: string | null;
  is_rated: boolean;
}