/**
 * The English Lounge — Auto-Forward Telegram Bot (Cloudflare Worker)
 * Zero external dependencies — pre-configured for all 3 channels -> Speaking Group.
 *
 * Only ONE thing needed to start:
 * Add Secret `BOT_TOKEN_ENV` in Cloudflare Settings -> Runtime variables and secrets.
 */

const SOURCE_USERNAMES = new Set([
  "theenglishloungechat",     // Vocabulary channel (@TheEnglishLoungeChat)
  "theenglishloungegrammar",  // Grammar channel (@TheEnglishLoungeGrammar)
  "theenglishloungeielts",    // IELTS channel (@TheEnglishLoungeIELTS)
]);

const TARGET_GROUP = "@TheEnglishLoungeSpeaking"; // Target group (1,513 members)
const ADMIN_ID = 7723488337;                      // Owner Telegram ID (@asikul_echo)

async function tgApi(botToken, method, params) {
  const url = `https://api.telegram.org/bot${botToken}/${method}`;
  const resp = await fetch(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(params),
  });
  const data = await resp.json();
  if (!data.ok) {
    console.error(`Telegram ${method} failed:`, JSON.stringify(data));
  }
  return data;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // Health check & one-click webhook helper
    if (request.method === "GET") {
      if (url.pathname === "/setup" && env.BOT_TOKEN_ENV) {
        const webhookUrl = `${url.origin}/`;
        const res = await tgApi(env.BOT_TOKEN_ENV, "setWebhook", {
          url: webhookUrl,
          allowed_updates: ["channel_post", "edited_channel_post", "message"],
        });
        return new Response(JSON.stringify({ webhook_url: webhookUrl, telegram: res }, null, 2), {
          headers: { "content-type": "application/json; charset=utf-8" },
        });
      }

      return new Response(
        JSON.stringify(
          {
            ok: true,
            bot_token_configured: Boolean(env.BOT_TOKEN_ENV),
            sources: [
              "@TheEnglishLoungeChat",
              "@TheEnglishLoungeGrammar",
              "@TheEnglishLoungeIELTS",
            ],
            target_group: TARGET_GROUP,
            admin_id: ADMIN_ID,
            setup_webhook_link: `${url.origin}/setup`,
          },
          null,
          2
        ),
        { headers: { "content-type": "application/json; charset=utf-8" } }
      );
    }

    if (request.method !== "POST") {
      return new Response("Method Not Allowed", { status: 405 });
    }

    const botToken = env.BOT_TOKEN_ENV;
    if (!botToken) {
      console.error("BOT_TOKEN_ENV secret is missing");
      return new Response("BOT_TOKEN_ENV not configured", { status: 500 });
    }

    let update;
    try {
      update = await request.json();
    } catch (_) {
      return new Response("Invalid JSON", { status: 400 });
    }

    // 1. Admin commands (only responds to owner ID 7723488337)
    const dm = update.message;
    if (dm && dm.from?.id === ADMIN_ID && typeof dm.text === "string") {
      const cmd = dm.text.trim().split(" ")[0].toLowerCase();
      if (cmd === "/start" || cmd === "/status") {
        await tgApi(botToken, "sendMessage", {
          chat_id: ADMIN_ID,
          text:
            `✅ The English Lounge Auto-Forward Bot চালু আছে!\n\n` +
            `📥 সোর্স চ্যানেল (৩টি):\n` +
            `• @TheEnglishLoungeChat (Vocabulary)\n` +
            `• @TheEnglishLoungeGrammar (Grammar)\n` +
            `• @TheEnglishLoungeIELTS (IELTS)\n\n` +
            `📤 টার্গেট গ্রুপ:\n` +
            `• ${TARGET_GROUP}\n\n` +
            `টেস্ট করতে লিখুন: /test`,
        });
        return new Response("ok");
      }
      if (cmd === "/test") {
        const testRes = await tgApi(botToken, "sendMessage", {
          chat_id: TARGET_GROUP,
          text: "✅ Auto-forward bot test successful!",
        });
        await tgApi(botToken, "sendMessage", {
          chat_id: ADMIN_ID,
          text: testRes.ok
            ? `✅ ${TARGET_GROUP} গ্রুপে টেস্ট মেসেজ পাঠানো হয়েছে!`
            : `❌ এরর: ${testRes.description || "বটটিকে গ্রুপে Admin বানান"}`,
        });
        return new Response("ok");
      }
    }

    // 2. Forward any new post from the 3 public channels -> Target Group
    const post = update.channel_post;
    if (!post || !post.chat?.id || !post.message_id) {
      return new Response("ok");
    }

    const username = String(post.chat.username || "").toLowerCase();
    if (!SOURCE_USERNAMES.has(username)) {
      return new Response("ok");
    }

    const fwd = await tgApi(botToken, "forwardMessage", {
      chat_id: TARGET_GROUP,
      from_chat_id: post.chat.id,
      message_id: post.message_id,
    });

    // Notify admin only if forwarding fails (e.g. missing Admin permission)
    if (!fwd.ok) {
      await tgApi(botToken, "sendMessage", {
        chat_id: ADMIN_ID,
        text: `⚠️ @${post.chat.username} থেকে ফরোয়ার্ড ব্যর্থ হয়েছে:\n${fwd.description || "Admin পারমিশন চেক করুন।"}`,
      });
    }

    return new Response("ok");
  },
};
