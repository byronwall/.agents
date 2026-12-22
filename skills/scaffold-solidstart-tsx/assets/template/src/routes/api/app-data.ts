import type { APIEvent } from "@solidjs/start/server";
import { read, update } from "../../server/store";

export async function GET() {
  return Response.json(await read(), {
    headers: { "Cache-Control": "no-store" },
  });
}

/** Adds an item, or sets `done` on the item with this id. */
export async function POST({ request }: APIEvent) {
  // Another website can post plain text to this server, but not JSON.
  if (!request.headers.get("content-type")?.startsWith("application/json")) {
    return new Response("Send JSON.", { status: 415 });
  }
  const body = await request.json();
  if (typeof body?.title === "string" && body.title.trim()) {
    const item = { id: crypto.randomUUID(), title: body.title.trim(), done: false };
    return Response.json(
      await update((data) => ({ ...data, items: [...data.items, item] })),
    );
  }
  if (typeof body?.id === "string" && typeof body.done === "boolean") {
    return Response.json(
      await update((data) => ({
        ...data,
        items: data.items.map((item) =>
          item.id === body.id ? { ...item, done: body.done } : item,
        ),
      })),
    );
  }
  return new Response("Send a title, or an id and done.", { status: 400 });
}
