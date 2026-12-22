import type { APIEvent } from "@solidjs/start/server";
import { onChange } from "../../server/store";

/** Sends one event each time the data folder changes. */
export function GET({ request }: APIEvent) {
  let stop = () => {};
  const stream = new ReadableStream<string>({
    start(controller) {
      controller.enqueue(": open\n\n");
      stop = onChange(() => controller.enqueue("data: changed\n\n"));
      request.signal.addEventListener("abort", () => stop());
    },
    cancel: () => stop(),
  });
  return new Response(stream.pipeThrough(new TextEncoderStream()), {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-store",
    },
  });
}
