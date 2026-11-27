import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError } from '../services/http';

interface CacheEntry {
  data: unknown;
  at: number;
}

/** Module-level cache shared by all components (keyed by query key). */
const cache = new Map<string, CacheEntry>();
/** In-flight requests, so concurrent consumers (and StrictMode double effects) share one request. */
const inflight = new Map<string, Promise<unknown>>();

interface QueryState<T> {
  data: T | undefined;
  error: ApiError | null;
  loading: boolean;
  /** Re-fetches ignoring the cache. */
  reload: () => void;
}

interface QueryOptions {
  /** Cache lifetime in ms (default 60s). */
  ttl?: number;
}

function run<T>(key: string, fetcher: () => Promise<T>): Promise<T> {
  const existing = inflight.get(key);
  if (existing) return existing as Promise<T>;
  const p = fetcher()
    .then((data) => {
      cache.set(key, { data, at: Date.now() });
      return data;
    })
    .finally(() => inflight.delete(key));
  inflight.set(key, p);
  return p;
}

/**
 * Minimal data-fetching hook with caching and request de-duplication.
 * Pass `key = null` to skip fetching (e.g. until a dependency is known).
 */
export function useQuery<T>(
  key: string | null,
  fetcher: () => Promise<T>,
  { ttl = 60_000 }: QueryOptions = {}
): QueryState<T> {
  const cached = key ? cache.get(key) : undefined;
  const [state, setState] = useState<{
    key: string | null;
    data: T | undefined;
    error: ApiError | null;
    loading: boolean;
  }>({
    key,
    data: cached?.data as T | undefined,
    error: null,
    loading: !!key && !cached,
  });
  const [nonce, setNonce] = useState(0);

  // Latest fetcher without making it an effect dependency (callers pass inline closures).
  const fetcherRef = useRef(fetcher);
  useEffect(() => {
    fetcherRef.current = fetcher;
  });
  const forceRef = useRef(false);

  useEffect(() => {
    if (!key) return;
    let active = true;
    const hit = cache.get(key);
    const fresh = hit && Date.now() - hit.at < ttl;

    if (fresh && !forceRef.current) {
      return;
    }
    if (forceRef.current) {
      cache.delete(key);
      forceRef.current = false;
    }

    run(key, () => fetcherRef.current())
      .then((result) => {
        if (!active) return;
        setState({ key, data: result, error: null, loading: false });
      })
      .catch((err: unknown) => {
        if (!active) return;
        setState({
          key,
          data: hit?.data as T | undefined,
          error: err instanceof ApiError ? err : new ApiError(String(err), null),
          loading: false,
        });
      });

    return () => {
      active = false;
    };
  }, [key, ttl, nonce]);

  const reload = useCallback(() => {
    forceRef.current = true;
    setState((prev) => ({ ...prev, loading: true, error: null }));
    setNonce((n) => n + 1);
  }, []);

  if (!key) {
    return { data: undefined, error: null, loading: false, reload };
  }

  if (state.key !== key) {
    return {
      data: cached?.data as T | undefined,
      error: null,
      loading: !cached,
      reload,
    };
  }

  return { data: state.data, error: state.error, loading: state.loading, reload };
}
