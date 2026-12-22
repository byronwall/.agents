import { createResource, onCleanup, onMount, Show } from "solid-js";
import { AppShell } from "../components/AppShell";
import type { AppData } from "../types/app-data";

async function request(body?: unknown): Promise<AppData> {
  const response = await fetch(
    "/api/app-data",
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : undefined,
  );
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export default function Home() {
  const [data, { mutate, refetch }] = createResource(() => request());

  onMount(() => {
    const changes = new EventSource("/api/changes");
    changes.onmessage = () => void refetch();
    onCleanup(() => changes.close());
  });

  // `latest` keeps the old list on screen while a refetch runs.
  return (
    <Show
      when={!data.error && data.latest}
      fallback={<p class="status">{data.error?.message ?? "Loading…"}</p>}
    >
      {(current) => (
        <AppShell
          data={current()}
          onSave={async (change) => mutate(await request(change))}
        />
      )}
    </Show>
  );
}
