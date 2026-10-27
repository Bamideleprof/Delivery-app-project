export type MessageType = 'text' | 'image' | 'system';

export interface Message {
  id: string;
  order_id: string;
  sender_id: string;
  message_type: MessageType;
  content: string;
  attachment_url: string | null;
  read_at: string | null;
  created_at: string;
}