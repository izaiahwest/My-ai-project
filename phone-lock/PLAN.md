# Phone Lock: custom anti-doom-scroll app (plan, draft 1, 2026-11-29)

Goal: TikTok only for posting, never for scrolling. Brick-level blocking + passes that close themselves + limits nobody (including Izaiah) can quietly loosen.

## How it works
- **Locked by default.** TikTok, Instagram, YouTube, Safari etc. show a block screen (Apple Screen Time shield). Same system-level block Brick uses.
- **Posting pass:** tap the NFC tag → chosen apps open for a set time → they lock again automatically. Daily cap + cooldown.
- **Loosening is slow, tightening is instant.** More passes / longer passes / turning it off → needs the keyholder's code, or waits 24 h. Making it stricter takes effect immediately.
- **Keyholder:** a trusted person holds the Screen Time passcode + the app's override code. Emergency unlock goes through them (or a long delay).
- **No easy escape:** the app blocks its own deletion; Screen Time passcode (keyholder) protects revoking access, deleting apps, Safari sites, date/time.
- **Optional:** pass only if a finished, unposted video is waiting in iCloud › TikTok Edits.

## Built with
Swift / SwiftUI, Apple FamilyControls + ManagedSettings + DeviceActivity (Screen Time API), Core NFC. Built and installed from his Mac with Xcode (cloud copy can't build iOS apps).

## Known limits (verify while building)
- Apple's background timers have a minimum interval (believed ~15 min), which may set the shortest pass length.
- Nothing on a phone is 100% bypass-proof; the keyholder passcode is the real lock.
- The rules must not be loosenable by asking Claude either: rule changes go through the same keyholder / 24 h delay.

## Needs from Izaiah
- Apple Developer account ($99/yr): his payment + login.
- Xcode installed on his Mac (free, large download).
- iPhone plugged into the Mac once to install; test it; answer interview questions.
- A keyholder (or choose delay-only).

## Rough timeline
1. Setup on his side: ~1 hour (account, Xcode, plug in phone).
2. v1 (block + NFC pass + auto re-lock + caps): built in 1–2 sessions, on his phone within the first week.
3. Week 2: live with it, close every bypass he finds, add keyholder/delay + video-ready rule.
4. After that it runs by itself. Only rule changes or fixes need a session.

## Interview (one at a time)
1. Apple Developer account + Xcode on the Mac: OK? → 2026-11-29: not yet; free 1-week trial first (see DECISIONS)
2. Which apps get blocked?
3. Pass length, passes per day, cooldown (weekday vs weekend).
4. Anything always allowed? (Camera, Messages, Maps, Daily Virals?)
5. Keyholder: who? or delay-only?
6. Where does the tag go?
7. Emergency rule: what counts, and how is it unlocked?
8. Keep Brick alongside, or replace it?
