import { A } from "@solidjs/router";

export default function NotFound() {
  return (
    <main class="app-shell">
      <h1>Page not found</h1>
      <A href="/">Go to the home page</A>
    </main>
  );
}
