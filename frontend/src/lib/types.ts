export type ImpersonationPreview = {context:string;active:boolean;actor_username:string;target_user_id:string|null;target_username:string|null;expires_at:string|null;method:string|null;remaining_seconds:number}
export type Role = 'admin' | 'manager' | 'operator' | 'readonly'
export type IdentityProfile = {phone:string;mobile:string;fiscal_code:string;birth_date:string|null;address:string;custom:Record<string,string>}
export type User = {
  presence?:'online'|'idle'|'offline';
  installation_mode?:'pending'|'enterprise'|'private';
  id: string; username: string; email: string; first_name: string; last_name: string;
  role: Role; active: boolean; is_owner?: boolean; account_source?: 'local'|'ldap'; locale: 'it' | 'en'; theme: 'light' | 'dark' | 'system';
  profile?:IdentityProfile; ldap_cache_expires_at?:string|null;
  notify_new_mail?: boolean; notify_errors?: boolean; totp_enabled?: boolean; mfa_required?: boolean; mfa_setup_required?: boolean; password_change_required?: boolean; strong_auth_policy?: string|null; passkey_enabled?:boolean
}
export type Mailbox = {
  private_owner_id?:string|null;dashboard_visible?:boolean;push_enabled?:boolean;
  id: string; name: string; description: string; email_address: string; mode: 'shared' | 'controlled';
  active: boolean; imap_host: string; imap_port: number; imap_security: string; imap_username: string;
  imap_folder: string; smtp_host: string; smtp_port: number; smtp_security: string; smtp_username: string;
  poll_seconds: number; last_sync_at: string | null; last_error: string | null;
  initial_sync_policy: 'all' | 'until_date' | 'none';
  initial_sync_cutoff_date: string | null;
  initial_snapshot_max_uid: number | null;
  initial_sync_status: 'pending' | 'in_progress' | 'completed';
  initial_sync_completed_at: string | null;
  initial_sync_imported_count: number; initial_sync_managed_count: number;
  offline?:boolean;
  permissions: { read: boolean; send: boolean; manage: boolean; bulk_send?:boolean; download?:boolean; workflow?:boolean; reply?:boolean; reply_only?:boolean; claim?:boolean; bcc?:boolean }
}
export type Message = {
  id: string; mailbox_id: string; direction: 'inbound' | 'outbound'; sender: string;
  recipients: string[]; cc: string[]; bcc: string[]; subject: string; preview: string;
  received_at: string; replied_at?:string|null; workflow_state: 'unmanaged' | 'managed' | 'spam' | null; is_receipt?:boolean; labels?:{id:string;name:string;color:string}[];
  source_kind?:'native'|'pst';
  transport_state?:'unknown'|'ordinary'|'recognized_unverified'|'anomalous'|'verified';
  unread_comments?:number;
  can_reject_assignment?:boolean;
  assignment_rejection?:{actor:string|null;reason:string};
  reply_lock?:{user_id:string;name:string;sending:boolean}|null;
  assigned_users?:{id:string;name:string}[]; assigned_groups?:{id:string;name:string}[];
  delivery_status: string | null; assigned_to_user_id: string | null; created_by_id: string | null;
  sent_by_name?:string|null; sender_attribution?:'xtrapec'|'provider_legacy'; size_bytes: number; internet_message_id: string | null;
  rfc_message_id?:string|null;
  body_text?: string; body_html?: string | null; is_pec_transport?: boolean; original_subject?: string | null;
  antivirus_state?: string
  original_sender?: string | null; original_recipients?: string[]; original_cc?: string[]; attachments?: { index: number; filename: string; content_type: string }[]
}
export type Audit = { id: string; at: string; action: string; actor_username: string | null; actor_user_id?:string|null;actor_email?:string|null;
  mailbox_id: string | null; message_id: string | null; ip: string | null; details: Record<string, unknown> }
export type Grant = { id: string; user_id: string; mailbox_id: string; can_read: boolean; can_send: boolean; can_manage: boolean; can_bulk_send:boolean }
export type Paginated<T> = { total: number; items: T[] }
