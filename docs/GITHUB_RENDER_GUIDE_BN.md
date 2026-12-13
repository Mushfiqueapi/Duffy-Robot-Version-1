# GitHub ও Render-এ Backend চালু করার নিয়ম

## A. API key তৈরি
তোমার প্রয়োজনীয় সার্ভিসগুলোর key/token:
- Gemini API key: Google AI Studio থেকে।
- Wit.ai server access token: Wit.ai app-এর Settings থেকে।
- Telegram bot token: BotFather দিয়ে bot তৈরি করলে পাওয়া যায় (ঐচ্ছিক)।
- Edge-TTS সাধারণ ব্যবহারে আলাদা API key চায় না, তবে এটি অনলাইন সার্ভিসের ওপর নির্ভরশীল।

**কোনো API key বা password কাউকে পাঠাবে না এবং GitHub-এ commit করবে না।**

## B. GitHub repository তৈরি (ফোন থেকেও)
1. Browser-এ `https://github.com` খোলো এবং sign in করো।
2. উপরের `+` চিহ্ন থেকে **New repository** নির্বাচন করো।
3. Repository name দাও: `Duffy-Robot-Version-One`।
4. Public বা Private নির্বাচন করো; Private বেশি উপযুক্ত।
5. **Add a README** চাইলে unchecked রাখো (ZIP-এর ফাইলগুলোই upload করবে), তারপর Create repository।
6. Repository page-এ **Add file → Upload files** নির্বাচন করো।
7. ZIP extract করে ভেতরের `backend` ফোল্ডারের ফাইলগুলো repository-র root-এ upload করো। অর্থাৎ `main.py`, `requirements.txt`, `Procfile` root-এ থাকবে। `esp32` ও `docs` চাইলে একই repository-তে আলাদা ফোল্ডার হিসেবে upload করতে পারো।
8. নিচে **Commit changes** চাপো।

> Render-এর Root Directory `backend` রাখবে যদি পুরো project root-এ `backend/` ফোল্ডারসহ upload করো। আর backend-এর ফাইলগুলো repository root-এ upload করলে Root Directory ফাঁকা রাখবে। এই দুই পদ্ধতি একসাথে মিশিও না।

## C. Render Web Service
1. `https://render.com` খোলো এবং GitHub দিয়ে sign in করো।
2. Dashboard → **New** → **Web Service**।
3. GitHub repository `Duffy-Robot-Version-One` connect করো।
4. যদি backend ফোল্ডার আলাদা রেখেছো:
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   যদি backend files repository root-এ রেখেছো, Root Directory ফাঁকা রাখো।
5. Instance type-এ free option থাকলে নির্বাচন করো। Free tier-এর sleep/usage limit থাকতে পারে; সবসময় online থাকার নিশ্চয়তা নেই।
6. **Environment** অংশে এই variables যোগ করো:
   - `APP_TOKEN` = নিজের তৈরি লম্বা গোপন string
   - `GEMINI_API_KEY` = Gemini key
   - `GEMINI_MODEL` = `gemini-2.0-flash`
   - `WIT_AI_TOKEN` = Wit.ai server token
   - `EDGE_TTS_VOICE` = `bn-BD-PradeepNeural`
   - `TELEGRAM_BOT_TOKEN` = Telegram token (ঐচ্ছিক)
7. Create Web Service / Deploy চাপো। Deploy log-এ Live দেখানো পর্যন্ত অপেক্ষা করো।
8. Render URL হবে যেমন `https://your-service-name.onrender.com`। Browser-এ `/health` যোগ করে খোলো:
   `https://your-service-name.onrender.com/health`
   JSON-এ `status: ok` দেখালে server চলছে।

## D. ESP32-তে Backend URL বসানো
`esp32/duffy_robot_v1.ino` ফাইলে:
- `BACKEND_URL`-এ তোমার Render URL বসাও।
- `APP_TOKEN`-এ Render-এর Environment-এ দেওয়া একই token বসাও।

এই firmware-এর বর্তমান মোটর ওয়েব কন্ট্রোল সরাসরি ESP32-তে চলে; Backend URL পরবর্তী voice integration-এর জন্য রাখা হয়েছে।

## E. ESP32 upload
Arduino IDE-তে Board Manager থেকে ESP32 platform install করো। তারপর Library Manager থেকে:
- WiFiManager by tzapu
- ArduinoJson by Benoit Blanchon

Board: **DOIT ESP32 DEVKIT V1** (বা ESP32 Dev Module, যদি DOIT profile না থাকে)।
Upload speed 115200 দিয়ে শুরু করো। Upload শেষে Serial Monitor 115200 baud-এ খোলো।

প্রথম boot-এ `Duffy-Robot-Setup` নামে hotspot আসবে:
1. ফোনে ওই Wi-Fi-তে connect করো।
2. captive portal না খুললে browser-এ `192.168.4.1` খোলো।
3. তোমার home Wi-Fi নির্বাচন করে password দাও।
4. ESP32 reboot হয়ে router-এ connect করবে। Serial Monitor-এ IP দেখাবে।
5. ফোন একই router Wi-Fi-তে রেখে ওই IP browser-এ খোলো।

## F. Backend API পরীক্ষা
`/docs` খুললে FastAPI interactive API page পাওয়া যাবে। `/health` key configured কিনা জানায়; key নিজে প্রকাশ করে না।

- `POST /chat` JSON: `{"text":"বাংলায় আমাকে পরিচয় দাও"}` এবং Header `X-App-Token` দিতে হবে।
- `POST /tts` JSON: `{"text":"হ্যালো, আমি ডাফি রোবট"}` এবং Header `X-App-Token` দিতে হবে। Response MP3 audio।
- `POST /stt`-এ audio file multipart field `audio` হিসেবে দিতে হবে এবং `X-App-Token` header দিতে হবে।
- Telegram-এর `/telegram/send` ও `/telegram/updates` ঐচ্ছিক।

## G. গুরুত্বপূর্ণ সমস্যা সমাধান
- Deploy failed: Render Logs দেখো; Build Command ও Root Directory ঠিক আছে কিনা যাচাই করো।
- `/health`-এ key false: Render Environment variables-এ বানান ঠিক আছে কিনা দেখো, তারপর redeploy/restart করো।
- Wit.ai 401: Server Access Token ভুল বা expired।
- Gemini error: key/model/API access যাচাই করো; প্রয়োজন হলে `GEMINI_MODEL`-এ তোমার account-এ উপলভ্য model দাও।
- Edge-TTS voice unavailable: অন্য উপলভ্য Bangla voice নির্বাচন করে `EDGE_TTS_VOICE` বদলাও।
- Free Render service idle হলে প্রথম request-এ চালু হতে সময় নিতে পারে। Free tier সবসময় চালু থাকার নিশ্চয়তা নয়।
