// src/index.ts
/// <reference types="wrangler" />

import { Router } from "itty-router";

/* --------------------------------------------------------------
   Types for the environment that Cloudflare Workers provides.
   `BOT_TOKEN_ENV` will be added as a secret via `wrangler secret`.
   -------------------------------------------------------------- */
export interface Env {
  BOT_TOKEN_ENV: string;
}

/* --------------------------------------------------------------
   Configuration – you can change these mappings as you need.
   -------------------------------------------------------------- */
const CHANNEL_TO_TARGET: Record<string, string> = {
  "-1001234567890": "-1001111111111",
  "-1009876543210": "-1002222222222",
  "-1001122334455": "-1003333333333",
  // add more pairs as needed
};

const DEFAULT_TARGET = ""; // যদি সস্পষ্ট ম্যাপ না থাকে, তবুও ফরোড করা যাবে না

/* --------------------------------------------------------------
   Telegram API helper – uses the token taken from `env`.
   -------------------------------------------------------------- */
async function forwardMessage(
  botToken: string,
  fromChatId: string,
  messageId: number,
  targetChatId: string
) {
  const tgApi = `https://api.telegram.org/bot${botToken}`;
  const url = `${tgApi}/forwardMessage`;

  const body = new URLSearchParams({
    chat_id: targetChatId,
    from_chat_id: fromChatId,
    message_id: messageId.toString(),
  });

  const resp = await fetch(url, {
    method: "POST",
    body,
    headers: {
      "content-type": "application/x-www-form-urlencoded",
    },
  });

  const data = await resp.json();
  if (!data.ok) {
    console.error(
      `❌ Forward failed (src:${fromChatId} → dst:${targetChatId})`,
      data
    );
  } else {
    console.log(
      `✅ Forwarded message ${messageId} from ${fromChatId} → ${targetChatId}`
    );
  }
}

/* --------------------------------------------------------------
   Router (HTTP endpoint for Telegram webhook)
   -------------------------------------------------------------- */
const router = Router();

router.post("/", async (request: Request, env: Env) => {
  const BOT_TOKEN = env.BOT_TOKEN_ENV; // সিক্রেট থেকে token নেয়া হলো

  if (!BOT_TOKEN) {
    console.error("BOT_TOKEN_ENV not set in environment");
    return new Response("Server error", { status: 500 });
  }

  const update = await request.json();

  // যেসব আপডেট দরকার না সেগুলো উপেক্ষা
  if (!update.message) {
    return new Response("ok");
  }

  const msg = update.message;
  const srcChatId = String(msg.chat?.id);
  const messageId = msg.message_id;

  // গন্তব্য নির্ধারণ
  const targetChatId = CHANNEL_TO_TARGET[srcChatId] ?? DEFAULT_TARGET;

  if (!targetChatId) {
    console.log(`⚠️ No mapping for source ${srcChatId}, ignored.`);
    return new Response("ok");
  }

  // Telegram‑এ ফরোড করা
  await forwardMessage(BOT_TOKEN, srcChatId, messageId, targetChatId);

  return new Response("ok");
});

router.all("*", () => new Response("Not Found", { status: 404 }));

/* --------------------------------------------------------------
   Exported handler – Workers‑এ `env` প্যারামিটার পাঠানো হবে।
   -------------------------------------------------------------- */
export default {
  async fetch(request: Request, env: Env) {
    return router.handle(request, env);
  },
};
