import { For } from "solid-js";
import type { AppData } from "../types/app-data";

interface AppShellProps {
  data: AppData;
  onSave: (change: { title: string } | { id: string; done: boolean }) => void;
}

export function AppShell(props: AppShellProps) {
  const add = (event: SubmitEvent) => {
    event.preventDefault();
    const form = event.currentTarget as HTMLFormElement;
    const title = String(new FormData(form).get("title")).trim();
    if (!title) return;
    props.onSave({ title });
    form.reset();
  };

  return (
    <main class="app-shell">
      <h1>__APP_TITLE__</h1>
      <form onSubmit={add}>
        <label>
          New item
          <input name="title" autocomplete="off" />
        </label>
        <button type="submit">Add</button>
      </form>
      <ul>
        <For each={props.data.items}>
          {(item) => (
            <li>
              <label>
                <input
                  type="checkbox"
                  checked={item.done}
                  onChange={(event) =>
                    props.onSave({ id: item.id, done: event.currentTarget.checked })
                  }
                />
                {item.title}
              </label>
            </li>
          )}
        </For>
      </ul>
    </main>
  );
}
