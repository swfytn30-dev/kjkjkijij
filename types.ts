export interface UserProfile {
  uid: string;
  displayName: string | null;
  username?: string;
  photoURL: string | null;
  email: string | null;
  bio?: string;
  isAdmin?: boolean; 
  isVerified?: boolean; 
}

export interface Reaction {
  userId: string;
  type: 'heart' | 'laugh' | 'shock';
}

export interface Comment {
  id: string;
  postId: string;
  authorId: string;
  authorName: string; 
  authorAvatar: string;
  content: string;
  createdAt: number;
  authorVerified?: boolean; 
}

export interface Post {
  id: string;
  authorId: string;
  isAnonymous: boolean;
  authorName?: string | null;
  authorAvatar?: string | null;
  authorVerified?: boolean; 
  
  content: string;
  backgroundColor: string;
  createdAt: number;
  reactions: Record<string, 'like' | 'laugh' | 'shock'>;
  commentCount: number;
  recipientId?: string;
}

export interface AppNotification {
  id: string;
  recipientId: string;
  senderId: string;
  senderName: string;
  senderAvatar: string;
  senderVerified?: boolean; 
  postId?: string;
  type: 'like' | 'comment' | 'follow' | 'admin_alert'; 
  createdAt: number;
  read: boolean;
  postContentSnippet?: string;
  message?: string; 
}

// New Type for Broadcasts
export interface Announcement {
  id: string;
  content: string;
  createdAt: number;
  senderName: string;
  type: 'broadcast';
}

export interface Chat {
  id: string;
  participants: string[];
  participantData: Record<string, { displayName: string; photoURL: string; isVerified?: boolean }>;
  lastMessage: string;
  lastMessageTime: number;
  seenBy: string[];
}

export interface ChatMessage {
  id: string;
  senderId: string;
  content: string;
  createdAt: number;
}