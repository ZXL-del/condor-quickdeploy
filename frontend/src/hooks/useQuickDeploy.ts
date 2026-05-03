import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type Mode,
  type QuickDeploySnapshot,
  type QuickDeploySuggestResponse,
} from "@/lib/api";

export function useSnapshot(server: string | null, connector: string, pair: string) {
  return useQuery<QuickDeploySnapshot>({
    queryKey: ["qd-snapshot", server, connector, pair],
    queryFn: () => api.qdSnapshot(server!, connector, pair),
    enabled: !!server && !!connector && !!pair,
    staleTime: 30_000,
  });
}

export function useSuggest(
  server: string | null,
  args: {
    connector: string; pair: string;
    capital_quote: number; mode: Mode;
    controller?: { type: string; name: string };
  } | null,
) {
  return useQuery<QuickDeploySuggestResponse>({
    queryKey: [
      "qd-suggest",
      server,
      args?.connector,
      args?.pair,
      args?.capital_quote,
      args?.mode,
      args?.controller?.type,
      args?.controller?.name,
    ],
    queryFn: () => api.qdSuggest(server!, args!),
    enabled: !!server && !!args,
    staleTime: 60_000,
  });
}

export function useDeploy(server: string | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Parameters<typeof api.qdDeploy>[1]) => api.qdDeploy(server!, body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["bots", server] });
    },
  });
}

export function useResuggest(server: string | null) {
  const qc = useQueryClient();
  return () => qc.invalidateQueries({ queryKey: ["qd-suggest", server] });
}
