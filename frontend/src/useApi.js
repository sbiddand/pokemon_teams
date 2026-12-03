import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

// Loads `path` again whenever it changes or `reload` is called.
// Keeps the previous data while reloading so the screen does not blank.
export function useApi(path) {
  const [state, setState] = useState({
    data: null,
    error: null,
    loading: true,
  });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState((current) => ({ ...current, error: null, loading: true }));
    api(path, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted)
          setState({ data, error: null, loading: false });
      })
      .catch((error) => {
        if (!controller.signal.aborted)
          setState({ data: null, error, loading: false });
      });
    return () => controller.abort();
  }, [path, version]);

  // Mark loading right away so callers never render a finished state in between.
  const reload = useCallback(() => {
    setState((current) => ({ ...current, loading: true }));
    setVersion((current) => current + 1);
  }, []);
  return { ...state, reload };
}
