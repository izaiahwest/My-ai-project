# Lock TikTok tonight, free (iPhone's own Screen Time)
About 5 minutes, with your key holder next to you. **They type every passcode. You look away.** Menu names can differ a little by iOS version.

1. Settings > Screen Time > **Lock Screen Time Settings**. They choose the passcode.
2. If it asks for an Apple Account for recovery, they use **theirs, not yours**. With yours, you could reset the passcode yourself.
3. Screen Time > **App Limits** > Add Limit > TikTok, plus the website tiktok.com. Set **45 minutes** (15 videos, 3 full minutes each). Turn on **Block at End of Limit**.
4. Screen Time > **Content & Privacy Restrictions** > App Store purchases > **Deleting Apps: Don't Allow**. This stops the delete-and-reinstall trick, which some people say resets the limit.
5. Test it: set 1 minute, open TikTok, wait. Then have them set the real number.

**His setup:** girlfriend holds the passcode. Brick stays on Instagram and YouTube. Views and comments happen on the laptop.
- Turn **Share Across Devices** off in Screen Time, so laptop time doesn't eat the phone's 45 minutes.

**Good to know**
- It counts all TikTok time, posting included. It can't tell posting from scrolling. That's what Post Pass adds.
- The limit resets at midnight.
- When time runs out, iPhone may still offer one extra minute.
- In an emergency, your key holder types the passcode.

Sources: Apple 102677 (passcode recovery), Apple 108806 (Screen Time), Apple Community threads. Not yet tested on Izaiah's phone.

---
# Do this first: every TikTok trip ends by itself (not yet tried on a phone)
Shortcuts > Automation > + > App > TikTok, **Is Opened**, **Run Immediately** > add **Wait** 180 seconds, then **Lock Screen**.
Each trip is 3 minutes, with no cap on how many times he posts. Weak spot: he can go right back in or delete it. The 45-minute limit is the hard stop.

---
# Optional, also free: leave TikTok and it locks again
Uses **Foqos** (free iPhone app) plus iPhone's **Shortcuts** app. Checked by reading Foqos's public code (its App Store version may differ), **not yet tried on a phone**.

**In Foqos**
1. New profile, only TikTok in it.
2. Strategy: the QR code one that you start by hand. Set one code as the only one that can stop it. Your key holder keeps that code.
3. Breaks **on**, multiple breaks **on**, 20 minutes total.
4. Schedule it every day. Break time counts per session, so a new session each day refills it.

**In Shortcuts > Automation** (both set to Run Immediately)
1. App > TikTok > **Is Closed** > add **End Foqos Break**.
2. App > TikTok > **Is Opened** > add **Wait 120 seconds**, then **End Foqos Break**.

**To post:** start a break in Foqos, post, swipe out. TikTok locks when you leave, or after 2 minutes if you don't.

**Weak spots:** you could delete the automations, or use the 20 minutes without a new video. Apple's own limit with the key holder's passcode stays on as the wall.
