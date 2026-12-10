import { useEffect, useState } from 'react';

// Runs fetcher() whenever `key` changes (and `enabled` is true).
// Returns { data, error, loading }.
export function useFetch(fetcher, key, enabled = true) {
  const [result, setResult] = useState({ key: null, data: null, error: null });

  useEffect(() => {
    if (!enabled) return;
    let ignore = false;       // a newer request has started, so drop this reply
    fetcher()
      .then((data) => {
        if (!ignore) setResult({ key, data, error: null });
      })
      .catch((e) => {
        if (!ignore) setResult({ key, data: null, error: e.message });
      });
    return () => {
      ignore = true;
    };
  }, [key, enabled]);

  // Is the stored result for the request we want right now?
  const current = enabled && result.key === key;
  return {
    data: current ? result.data : null,
    error: current ? result.error : null,
    loading: enabled && !current,
  };
}