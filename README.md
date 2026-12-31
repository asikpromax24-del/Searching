# The English Lounge — Auto-Forward Bot (Ready to Launch)

সব চ্যানেল, গ্রুপ ও আপনার Admin ID আগে থেকেই সেট করে দেওয়া আছে:
- **Source 1 (Vocabulary):** `@TheEnglishLoungeChat`
- **Source 2 (Grammar):** `@TheEnglishLoungeGrammar`
- **Source 3 (IELTS):** `@TheEnglishLoungeIELTS`
- **Target Group (Speaking):** `@TheEnglishLoungeSpeaking`
- **Admin ID:** `7723488337`

## শুধু ৩টি কাজ করলেই চালু!
1. এই ফাইলগুলো GitHub-এ আপলোড করে Cloudflare Workers-এ ইমপোর্ট/ডিপ্লয় করুন।
2. Cloudflare Dashboard → **Settings → Runtime variables and secrets → Add variable** গিয়ে **`BOT_TOKEN_ENV`** নামে আপনার `@BotFather` টোকেনটি (Secret হিসেবে) সেভ করুন।
3. বটটিকে ৩টি চ্যানেল ও `@TheEnglishLoungeSpeaking` গ্রুপে **Admin** বানিয়ে দিন, তারপর আপনার Worker লিংকের শেষে **`/setup`** যোগ করে ব্রাউজারে একবার ওপেন করুন (যেমন: `https://<YOUR_WORKER>.workers.dev/setup`)।

## অ্যাডমিন কমান্ড (শুধু আপনার ID `7723488337`-এর জন্য)
- `/status` — বটের অবস্থা দেখুন
- `/test` — টার্গেট গ্রুপে টেস্ট মেসেজ পাঠান
