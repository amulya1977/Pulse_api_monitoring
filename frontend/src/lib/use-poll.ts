import { useCallback, useEffect, useState } from "react";
import { errorMessage } from "./ui";

interface Result<T> { data: T | null; error: string | null }

export function usePoll<T>(load: () => Promise<T>, interval = 5000) {
  const [result, setResult] = useState<Result<T>>({ data: null, error: null });
  const [version, setVersion] = useState(0);
  const refresh = useCallback(() => setVersion((value) => value + 1), []);

  useEffect(() => {
    let stopped = false;
    let timer: number | undefined;
    async function update() {
      try {
        const data = await load();
        if (!stopped) setResult({ data, error: null });
      } catch (error) {
        if (!stopped) setResult((previous) => ({ ...previous, error: errorMessage(error) }));
      } finally {
        if (!stopped) timer = window.setTimeout(update, interval);
      }
    }

    void update();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [load, interval, version]);

  return { ...result, refresh };
}
