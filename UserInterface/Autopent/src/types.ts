// Message type
export interface Message {
  text: string;
  isUser: boolean;
  timestamp?: Date; // Optional for future use
}