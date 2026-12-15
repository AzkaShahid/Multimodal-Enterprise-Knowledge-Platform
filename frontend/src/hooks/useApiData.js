
import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import { getErrorMessage } from "../api/client";

export default function useApiData(fetcher) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const requestId = useRef(0);

  const reload = useCallback(async () => {
    const id = ++requestId.current;

    setLoading(true);
    setError("");

    try {
      const result = await fetcher();

      if (id === requestId.current) {
        setData(result);
      }

      return result;
    } catch (error) {
      if (id === requestId.current) {
        setError(getErrorMessage(error));
      }
    } finally {
      if (id === requestId.current) {
        setLoading(false);
      }
    }
  }, [fetcher]);

  useEffect(() => {
    const timeoutId = setTimeout(() => {
      reload();
    }, 0);

    return () => {
      clearTimeout(timeoutId);
      requestId.current = -1;
    };
  }, [reload]);

  return { data, loading, error, reload };
}
