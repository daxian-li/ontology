// API 响应类型 — 按业务模块扩展

export interface ApiResponse<T> {
  success: boolean
  data: T
  error?: { code: string; message: string }
}

export interface PaginatedResponse<T> {
  success: boolean
  data: T[]
  meta: { page: number; page_size: number; total: number }
}
