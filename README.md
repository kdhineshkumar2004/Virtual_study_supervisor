# Study Supervisor – Mobile (installable web app)

The phone version of Study Supervisor. Same idea as the desktop app: a study timer that uses the **front camera** to check you are still at your desk and alerts you (sound, vibration, notification) when you walk away.

- 100% on-device: the face check runs in the browser. No photo or video is stored or uploaded.
- Face detection is a JavaScript port of the same OpenCV LBP frontal-face cascade family used on the desktop.
- Works offline once opened (service worker), keeps your history in the phone's local storage.
- Keeps the screen awake during a session (Wake Lock).

## Put it on your phone

1. Publish this folder over HTTPS. The camera only works on HTTPS. The easiest way is GitHub Pages (Settings → Pages → deploy the `gh-pages` branch, root folder).
2. Open the page in **Chrome on Android**. Open the ⋮ menu and choose **Install app** (or **Add to Home screen**).
3. Allow camera access when you start a session. Turn on **Notifications** in Settings if you want them.

Want a real `.apk`? Paste your published URL into <https://www.pwabuilder.com>, choose Android, and download the package. It wraps this exact app.

## Tips

- Prop the phone up so the front camera can see your face. Keep the app open and the screen on. Android pauses cameras in background tabs.
- Good light helps. The detector is tuned for a face roughly 40–70 cm from the camera.

## Run locally

```
cd mobile
python -m http.server 8000
```
Open `http://localhost:8000` (localhost counts as secure, so the camera works).
