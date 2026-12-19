export type Role = "student" | "institution" | "aicte";
export interface User { id: number; name: string; email: string; role: Role }
export type Row = Record<string, any>;
