# Pin ও প্রথম মোটর পরীক্ষা

## L298N
ENA=25, IN1=26, IN2=27, ENB=14, IN3=32, IN4=33।

যদি L298N board-এ ENA/ENB jumper লাগানো থাকে, PWM speed control-এর জন্য jumper খুলে ENA/ENB GPIO-তে সংযোগ দিতে হবে। মোটরের supply ESP32-এর 3.3V pin থেকে দেবে না। ESP32 ও motor driver-এর GND common করতে হবে। মোটরের জন্য উপযুক্ত আলাদা battery supply ব্যবহার করবে।

## Audio pins (এই firmware-এ এখনো ব্যবহার করা হয়নি)
INMP441: SCK 19, WS 18, SD 21, L/R GND।
MAX98357A: BCLK 23, LRC 4, DIN 22।

মাইক্রোফোন/অ্যাম্প্লিফায়ার যুক্ত করার আগে pin conflict নেই নিশ্চিত করো। Amp ও speaker power wiring-এর জন্য module datasheet অনুসরণ করো।

## Motor test
1. Robot-এর wheels মাটি থেকে তুলে রাখো।
2. প্রথমে power off রেখে wiring double-check করো।
3. ESP32 চালু করে Wi-Fi setup করো।
4. Browser থেকে ESP32 IP খোলো।
5. Forward/Left/Right/Backward একবারে অল্প সময়ের জন্য পরীক্ষা করো।
6. কোনো দিক উল্টো হলে power off করে সংশ্লিষ্ট motor-এর দুই wire অদলবদল করো।
7. Stop button সবসময় কাজ করছে কিনা পরীক্ষা করো।

কোডে প্রতিটি movement request সর্বোচ্চ 2000 ms-এ সীমাবদ্ধ।
