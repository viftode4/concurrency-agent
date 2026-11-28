import { useQuery } from '@tanstack/react-query'
import {
  fetchSuites,
  fetchConfig,
  fetchDemo,
  fetchResults,
  fetchSource,
  fetchPrompt,
  fetchGroundTruth,
} from '@/lib/api'

export const useSuitesQuery = () =>
  useQuery({ queryKey: ['suites'], queryFn: fetchSuites })

export const useConfigQuery = () =>
  useQuery({ queryKey: ['config'], queryFn: fetchConfig })

export const useDemoQuery = () =>
  useQuery({ queryKey: ['demo'], queryFn: fetchDemo })

export const useResultsQuery = () =>
  useQuery({ queryKey: ['results'], queryFn: fetchResults })

export const useSourceQuery = (path: string | null) =>
  useQuery({
    queryKey: ['source', path],
    queryFn: () => fetchSource(path!),
    enabled: !!path,
  })

export const useGroundTruthQuery = (path: string | null) =>
  useQuery({
    queryKey: ['ground-truth', path],
    queryFn: () => fetchGroundTruth(path!),
    enabled: !!path,
  })

export const usePromptQuery = (path: string | null, mode: string) =>
  useQuery({
    queryKey: ['prompt', path, mode],
    queryFn: () => fetchPrompt(path!, mode),
    enabled: !!path,
  })
