export type ApiErrorKind = 'network' | 'http' | 'parse'

export class ApiError extends Error {
  readonly kind: ApiErrorKind
  readonly status?: number

  constructor(kind: ApiErrorKind, message: string, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.kind = kind
    this.status = status
  }

  static network(message: string) {
    return new ApiError('network', message)
  }

  static http(status: number, message: string) {
    return new ApiError('http', message, status)
  }

  static parse(message: string) {
    return new ApiError('parse', message)
  }
}
