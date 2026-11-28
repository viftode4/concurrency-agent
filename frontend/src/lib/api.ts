import type {
  SuitesMap,
  SourceResponse,
  ConfigResponse,
  DemoResponse,
  PromptResponse,
  GroundTruthResponse,
} from '@/types/api'
import { ApiError } from './api-error'

async function safeFetch(url: string, init?: RequestInit): Promise<Response> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch (err) {
    throw ApiError.network(err instanceof Error ? err.message : 'Network error')
  }
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw ApiError.http(res.status, text || `HTTP ${res.status}`)
  }
  return res
}

async function safeJson<T>(res: Response): Promise<T> {
  try {
    return await res.json()
  } catch (err) {
    throw ApiError.parse(err instanceof Error ? err.message : 'Failed to parse JSON')
  }
}

export async function fetchSuites(): Promise<SuitesMap> {
  const res = await safeFetch('/api/suites')
  return safeJson(res)
}

export async function fetchSource(path: string): Promise<SourceResponse> {
  const res = await safeFetch(`/api/source?path=${encodeURIComponent(path)}`)
  return safeJson(res)
}

export async function fetchConfig(): Promise<ConfigResponse> {
  const res = await safeFetch('/api/config')
  return safeJson(res)
}

export async function fetchDemo(): Promise<DemoResponse> {
  const res = await safeFetch('/api/demo')
  return safeJson(res)
}

export async function fetchPrompt(
  path: string,
  mode: string,
): Promise<PromptResponse> {
  const res = await safeFetch(
    `/api/prompt?path=${encodeURIComponent(path)}&mode=${mode}`,
  )
  return safeJson(res)
}

export async function fetchGroundTruth(path: string): Promise<GroundTruthResponse> {
  const res = await safeFetch(`/api/ground-truth?path=${encodeURIComponent(path)}`)
  return safeJson(res)
}

export async function fetchResults(): Promise<Record<string, unknown>> {
  const res = await safeFetch('/api/results')
  return safeJson(res)
}

export async function uploadCode(code: string, filename: string): Promise<{ path: string; name: string }> {
  const res = await safeFetch('/api/upload-code', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code, filename }),
  })
  return safeJson(res)
}
